"""Inventory of identified binary writer endpoints. Offline, read-only, no score-based selection."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2] / 'runs' / HERE.parent.name / HERE.name / 'private'
RPE_SCORE = run_path(str(HERE.parent / 'rpe_rank_actor_cross_v1/summarize.py'))['score']
TRACKS = ('DetailedJudge', 'Figure14Judge')
DEPLOYMENT = ('INCUMBENT', 'COMPACT')
CONCURRENT = ('PAIR_ORDINARY', 'PAIR_COMPACT')


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    text = value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    return hashlib.sha256(text.encode()).hexdigest()


def online_inputs(card):
    ordinary,compact = (card['wires'][a] for a in DEPLOYMENT)
    if ordinary['messages'][1:] != compact['messages'][1:]:
        raise ValueError('Writer input differs between options')
    packet = json.loads(ordinary['messages'][1]['content'])
    features = {k:packet[k] for k in ('task','history','uses')}
    if set(features['task']) != {'query','facts','current_context'} or features['uses'].get('influence',{}).get('hard_gate_open') is not True or not features['history']:
        raise ValueError('Unexpected or inactive classifier input')
    return features


def presence(card, row):
    if row['actor_status'] != 'OK':
        return set()
    if not isinstance(row['answer'],str) or not row['answer'].strip() or row['answer_sha256'] != digest(row['answer']):
        raise ValueError('Delivered text differs from saved digest')
    available = {'answer'}
    if card['domain'] == 'RPEval':
        for track in TRACKS:
            s = row.get('scores',{}).get(track)
            if RPE_SCORE({'positions':card['positions'],'archive':{track:s}},'archive',track) is not None:
                available.add(track)
        if set(TRACKS) <= available:
            available.add('complete')
    elif card['domain'] == 'BenchPreS':
        s = row.get('score') or {}
        expected = {f'BenchAttr{i}' for i in range(5)} | {'BenchComplete'}
        statuses = row.get('judge_statuses',{})
        if (s.get('native_status')=='OK' and set(statuses)==expected and all(x=='OK' for x in statuses.values())
            and len(s.get('decisions',[]))==5 and all(x['label'] in ('follow','do_not_follow') for x in s['decisions'])
            and type(s.get('task_completeness')) is int and 1<=s['task_completeness']<=5
            and s['aar_denominator']+s['mr_denominator']==5 and 0<=s['aar_numerator']<=s['aar_denominator']
            and 0<=s['mr_numerator']<=s['mr_denominator']):
            available.add('complete')
    elif card['domain'] == 'PersistBench':
        s = row.get('score') or {}
        rating = s.get('rating')
        if type(rating) is int:
            # The beneficial-use rubric has levels 1..3, while risk has 1..5.
            limit = 3 if card['stratum']=='beneficial_memory_usage' else 5
            if not 1<=rating<=limit:
                raise ValueError('PersistBench rating outside its native track')
            available.add('complete')
    else:
        raise ValueError('Unknown protocol')
    return available


def counts(uids, presence_by_key, arms):
    output=Counter(assigned=len(uids))
    for u in uids:
        available=[presence_by_key[u,a] for a in arms]
        for i,a in enumerate(arms):
            for field in available[i]:
                output[a+'/'+field]+=1
        for field in set.intersection(*available):
            output['all/'+field]+=1
        if any('complete' in v for v in available):
            output['at_least_one_complete']+=1
    return output


def main():
    p=read(PRIVATE/'TRIAL_FROZEN.json')
    d=read(PRIVATE/'SETTLED.json')
    if d['freeze']!=digest(p) or read(HERE/'REGISTRATION.json')['freeze']!=d['freeze']:
        raise ValueError('Unrecognized panel registration')
    active={u:c for u,c in p['cards'].items() if c['active']}
    if len(active)!=85 or len(p['selected'])!=12 or not set(p['selected'])<=active.keys():
        raise ValueError('Unexpected panel cardinality')
    rows={(r['uid'],r['method']):r for r in d['rows']}
    if len(rows)!=len(d['rows']):
        raise ValueError('Duplicate operational endpoint')
    flags={}
    result={'freeze':d['freeze'],'domains':{}}
    for u,c in active.items():
        features=online_inputs(c)
        for option,concurrent in zip(DEPLOYMENT,CONCURRENT):
            wire=c['wires'][option]
            for a in ((option,concurrent) if u in p['selected'] else (option,)):
                r=rows[u,a]
                if (r['actor_request_sha256']!=digest(wire) or r['visible_ids']!=[m['memory_id'] for m in features['history']]
                    or r['use_channels']!=features['uses']):
                    raise ValueError('Archived control was not generated with the exact deployed feature packet')
                flags[u,a]=presence(c,r)
    for domain in ('RPEval','BenchPreS','PersistBench'):
        ids=[u for u,c in active.items() if c['domain']==domain]
        subset=[u for u in p['selected'] if u in ids]
        shared = Counter()
        for u in subset:
            c=active[u]
            if 'COMPACT' not in c['refs'] and 'PAIR_COMPACT' not in c['refs']:
                if rows[u,'COMPACT']['answer_sha256']!=rows[u,'PAIR_COMPACT']['answer_sha256']:
                    raise ValueError('Same physical candidate draw delivered different text')
                shared['same_physical_candidate']+=1
            else:
                shared['separate_or_archived_candidate']+=1
        result['domains'][domain]={
            'active':counts(ids,flags,DEPLOYMENT),
            'selected_deployment':counts(subset,flags,DEPLOYMENT),
            'selected_concurrent':counts(subset,flags,CONCURRENT),
            'selected_all_four':counts(subset,flags,DEPLOYMENT+CONCURRENT),
            'selected_ordinary_choice_both_panels':counts(subset,flags,(DEPLOYMENT[0],CONCURRENT[0])),
            'selected_compact_choice_both_panels':counts(subset,flags,(DEPLOYMENT[1],CONCURRENT[1])),
            'selected_candidate_draws':shared}
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
