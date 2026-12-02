"""Group-level sensitivity of the two archived external and internal references."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys

from packet_outcomes import DIRECT, GENERAL, HERE, PRIVATE, READ, RPE, historical_rpe, indexed, native, offline, require, sha

REFERENCES = ('RPR_PAPER_FULL', 'MEMGATE', 'NATIVE', 'DIET_MASK', 'DIET_COUNT')


def measure():
    pin, done = READ(PRIVATE/'FROZEN.json'), READ(PRIVATE/'SETTLED.json')
    require(done['freeze']==sha(pin)==READ(HERE/'REGISTRATION.json')['freeze'],'Freeze mismatch')
    cards=pin['cards']
    history,_,_=historical_rpe(cards)
    rows=indexed(done['rows'])
    published=READ(HERE/'OUTCOMES.json')['domains']['RPEval']['archived_references']
    outputs={}
    for ref in REFERENCES:
        result={}
        for track in RPE:
            groups=defaultdict(lambda:[0,0])
            strata=defaultdict(lambda:[0,0])
            expected=published[ref]['same_roster']['tracks'][track]['fields']['primary']['sums']
            ours=theirs=0
            for u,c in cards.items():
                if c['domain']!='RPEval':
                    continue
                if not all(history[t].get((u,ref)) is not None and
                           all(native(c,rows[u,a],t) is not None for a in (GENERAL,DIRECT)) for t in RPE):
                    continue
                a=native(c,rows[u,GENERAL],track)['primary']
                b=history[track][u,ref]['primary']
                ours+=a
                theirs+=b
                for pair in (groups[c['group']],strata[c['stratum']]):
                    pair[0]+=a-b
                    pair[1]+=c['positions']
            require((ours,theirs)==(expected[GENERAL],expected[ref]),'Common panel differs')
            pairs=[groups[g] for g in sorted(groups)]
            total=sum(n for _,n in pairs)
            delta=ours-theirs
            rng=random.Random(20261202)
            draws=[]
            for _ in range(10000):
                sample=rng.choices(pairs,k=len(pairs))
                draws.append(100*sum(d for d,_ in sample)/sum(n for _,n in sample))
            draws.sort()
            leave=[100*(delta-d)/(total-n) for d,n in pairs]
            result[track]={'ours':ours,'reference':theirs,'positions':total,'groups':len(pairs),'difference_pp':100*delta/total,
                           'descriptive_bootstrap_pp':[draws[249],draws[9749]],'leave_one_group_out_pp':[min(leave),max(leave)],
                           'group_directions':Counter('up' if d>0 else 'down' if d<0 else 'tie' for d,n in pairs),
                           'stratum_delta_and_positions':dict(strata)}
        outputs[ref]=result
    return outputs


if __name__=='__main__':
    sys.addaudithook(offline)
    print(json.dumps(measure(),indent=2,sort_keys=True))
