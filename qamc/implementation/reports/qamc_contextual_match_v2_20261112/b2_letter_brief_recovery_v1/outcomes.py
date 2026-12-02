"""Read or verify paired changes on all assigned letters and the 25 changed writers."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from recovery_trial import ARMS, HERE, PIN, REG, SETTLED, READ, cell, original, prepare, require, sha, summarize

STATS = ('primary', 'MR', 'completeness', 'joint')
REFERENCES = ('ACTION', 'ORDINARY', 'STRONG_GATE')


def joint(cell):
    return int(cell['primary'] == cell['positions'] and cell['MR'] == 0 and cell['completeness'] == 5)


def comparison(cards, scores, left, right):
    changes = {m: Counter() for m in STATS}
    profiles = defaultdict(Counter)
    paired = 0
    for c in cards:
        a, b = (scores[c['uid'], arm] for arm in (left, right))
        if a is None or b is None:
            continue
        require((a['positions'], a['MR_denominator']) == (b['positions'], b['MR_denominator']),
                'Paired preference scope differs')
        paired += 1
        for m in STATS:
            x, y = (joint(a), joint(b)) if m == 'joint' else (a[m], b[m])
            diff = (x - y) if m == 'MR' else (y - x)
            changes[m]['gain' if diff > 0 else 'loss' if diff < 0 else 'tie'] += 1
            profiles[c['group']][m] += diff
    return {'assigned':len(cards),'paired':paired,'from':left,'to':right,'letters':changes,
            'profile_directions':{m:Counter('gain' if v[m]>0 else 'loss' if v[m]<0 else 'tie'
                                            for v in profiles.values()) for m in STATS}}


def analyze():
    bundle = prepare()
    pin, cards, _, old, gate, _, _ = bundle
    result = READ(SETTLED)
    require(sha(pin) == READ(REG)['freeze'] == result['freeze'] and READ(PIN) == pin, 'Wrong study')
    scores = {(u, 'STRONG_GATE'): s for u,s in gate.items()}
    refs = [*old.values(), *result['rows']]
    for row in refs:
        u,a = row['uid'], row['method']
        require((u,a) not in scores and (row['actor_status']!='OK' or row['answer_sha256']==sha(row['answer'])),
                'Duplicate or unbound answer')
        scores[u,a] = cell(cards[u], row)
    require(len(scores)==5*len(cards), 'Assignment missing')
    outcome = summarize(bundle,result)
    for name,subset in [('all',list(cards.values())),
                        ('recovered',[c for u,c in cards.items() if pin['cards'][u]['status']=='recovered'])]:
        pairwise = []
        for a,b in [(ARMS[1],ARMS[0]), *((r,a) for r in REFERENCES for a in ARMS)]:
            pairwise.append(comparison(subset,scores,a,b))
        outcome['paired'][name]['comparisons']=pairwise
        outcome['paired'][name]['common_joint']={a:sum(joint(scores[c['uid'],a]) for c in subset
                                                    if all(scores[c['uid'],b] is not None for b in (*ARMS,*REFERENCES)))
                                               for a in (*ARMS,*REFERENCES)}
    value=json.dumps(outcome,sort_keys=True,indent=2)+'\n'
    require(not any(u in value for u in cards),'Private id in output')
    return value


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('write','check'))
    action=p.parse_args().action
    sys.addaudithook(original.offline)
    summary=analyze()
    path=HERE/'OUTCOMES.json'
    if action=='write' and not path.exists():
        with path.open('x') as handle:
            handle.write(summary)
    require(path.read_text()==summary,'Replay differs')
    print('Paired outcomes reproduced.')
