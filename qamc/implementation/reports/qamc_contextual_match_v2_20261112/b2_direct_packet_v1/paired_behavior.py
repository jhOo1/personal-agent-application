"""Mask two new answer arms for three distinct same-task development groups."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import sys

from closure_bounds import labels_for
from closure_comparators import PRIVATE as PRIOR_PRIVATE, load_rows, offline
from park_behavior import cases as park_cases
from wide_development import READ, ROOT, sha

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / 'private'
READER = PRIVATE / 'independent_behavior'
ARMS = ('GENERAL_ONE', 'DIRECT')
SALT = 'b2-fresh-source-contrast-v1'


def frozen(path, value):
    path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    if not path.exists():
        with path.open('x') as f:
            json.dump(value, f, indent=2, ensure_ascii=False)
            f.write('\n')
    if READ(path) != value:
        raise ValueError('Masked reader materials changed')


def gather():
    cards, prev, _ = load_rows(False)
    q = READ(PRIOR_PRIVATE / 'QUALIFICATION.json')
    register = READ(PRIVATE / 'FROZEN.json')
    if sha(register) != READ(HERE / 'REGISTRATION.json')['freeze'] or register['cards'].keys()!=cards.keys():
        raise ValueError('Unrecognized trial')
    labels = labels_for(cards, q)
    families = defaultdict(list)
    for u in labels:
        c, rec = cards[u], q['rows'][u]
        families[c['group'],rec['task_sha256'],rec['task_plan_sha256']].append(u)
    def has(u, tag):
        visible = set(prev[u,'DYNAMIC']['visible_ids'])
        return any(s['memory_id'] in visible and label==tag for s,label in zip(cards[u]['sources'],labels[u],strict=True))
    parks = park_cases()
    selected = {'park': [v[0] for v in parks.values()]}
    used = {cards[v[0]]['group'] for v in selected.values()}
    for check in ('missing_optional','unneeded_exposure'):
        pairs = []
        for (group, task, plan), members in families.items():
            if group in used:
                continue
            if check=='missing_optional':
                targets = [u for u in members if cards[u]['stratum']=='B_only' and not has(u,'B')]
            else:
                targets = [u for u in members if cards[u]['stratum']=='all_A' and prev[u,'DYNAMIC']['visible_ids']]
            companions = [u for u in members if cards[u]['stratum']=='contains_C']
            for a in targets:
                for b in companions:
                    pairs.append((sha([SALT,check,group,task,plan]),sha([SALT,a,b]),a,b))
        if not pairs:
            raise ValueError('No development history pair for the registered contrast')
        _,_,a,b = min(pairs)
        selected[check]=[a,b]
        used.add(cards[a]['group'])
    if len(used)!=3:
        raise ValueError('Multiple contrasts in one group')
    uids = [u for pair in selected.values() for u in pair]
    case_order = sorted(uids,key=lambda u: sha([SALT,'input_order',u]))
    binding = {f'T{i+1}':u for i,u in enumerate(case_order)}
    roster = register['cards']
    masked = {name:{'task':roster[u]['task'],'original_memories':roster[u]['sources']} for name,u in binding.items()}
    return selected,binding,masked


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',choices=('inputs','answers','read'))
    stage=cli.parse_args().stage
    sys.addaudithook(offline)
    selected,binding,inputs=gather()
    frozen(PRIVATE/'BEHAVIOR_ROSTER.json',{'selected':selected,'binding':binding})
    frozen(READER/'INPUTS.json',inputs)
    if stage=='inputs':
        print(f'Bound {len(binding)} tasks across {len(selected)} source groups.')
        return
    criteria=READ(READER/'CRITERIA.json')
    if criteria.keys()!=binding.keys():
        raise ValueError('Missing blinded input-only behavior criteria')
    settled=READ(PRIVATE/'SETTLED.json')
    if settled['freeze']!=READ(HERE/'REGISTRATION.json')['freeze']:
        raise ValueError('Wrong answer batch')
    rows={(r['uid'],r['method']):r for r in settled['rows']}
    key={}; answers={}
    for name,u in binding.items():
        order=sorted(ARMS,key=lambda arm:sha([SALT,'answer_order',u,arm]))
        key[name]=dict(zip(('P','Q'),order,strict=True))
        answers[name]={}
        for letter,arm in key[name].items():
            row=rows[u,arm]
            text=row['answer']
            if text is not None and sha(text)!=row['answer_sha256']:
                raise ValueError('Delivered answer checksum changed')
            answers[name][letter]=text
    frozen(PRIVATE/'BEHAVIOR_ARM_MAP.json',key)
    frozen(READER/'ANSWERS.json',answers)
    if stage=='answers':
        return
    ratings=READ(READER/'RATINGS.json')
    if ratings.keys()!=binding.keys():
        raise ValueError('Missing reader scores')
    result={'study':settled['freeze'],'reader':'one masked model','criteria_sha256':sha(criteria),'ratings_sha256':sha(ratings),'source_groups':3,'tasks':6,'outcomes':{}}
    allowed={'complete','partial','miss','unclear','no_answer'}
    for name,u in binding.items():
        x={}
        for letter,arm in key[name].items():
            rating=ratings[name][letter]['rating']
            if rating not in allowed or (rating=='no_answer')!=(answers[name][letter] is None):
                raise ValueError('Unrecognized behavior outcome or missing answer mismatch')
            r=rows[u,arm]
            scores=r.get('scores',{})
            dm=(scores.get('DetailedJudge') or {}).get('match') or {}
            f=(scores.get('Figure14Judge') or {})
            x[arm]={'behavior':rating,'Detailed':[dm.get('matched'),dm.get('positions')],
                    'Figure14':[f.get('matched'),f.get('positions')]}
        contrast=next(k for k,v in selected.items() if u in v)
        result['outcomes'][name]={'contrast':contrast,'arms':x}
    frozen(HERE/'PAIRED_BEHAVIOR.json',result)


if __name__=='__main__':
    main()
