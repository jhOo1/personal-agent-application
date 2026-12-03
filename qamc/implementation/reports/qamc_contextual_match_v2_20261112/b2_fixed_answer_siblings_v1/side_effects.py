"""Decompose paired whole-answer success by held-fixed side and source group."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if not os.getenv('QAMC_SIDE_REPLAY'):
    os.environ['QAMC_SIDE_REPLAY'] = str(Path(__file__).resolve())
    shell = (HERE/'run.sh').read_text()
    marker = 'script="$1/compare.py"'
    assert shell.count(marker) == 1
    os.execvp('bash', ['bash', '-c', shell.replace(marker, 'script="$QAMC_SIDE_REPLAY"'), str(HERE/'run.sh')])

import completion as c
pin, (pairs,cards,answers,wires,marks,jobs) = c.old.main(completion=c.capture)
assert pin == c.READ(c.PIN) and c.READ(c.REG) == c.registration(pin)
for uid,t,donor,h in pin['aliases']:
    path = c.old.stage_file(c.RUN,t,donor,c.ARM,h)
    marks[uid,c.ARM,t] = c.old.grade(path,cards[uid],answers[uid,c.ARM],t,pin['service'],cards)

reference = c.READ(c.RESULTS)['figure17_vs_qamc']['by_non_A_history']
result = {}
for stratum,registered in reference.items():
    counts = Counter()
    by_source = defaultdict(list)
    by_request = defaultdict(list)
    for a,b in pairs:
        if cards[b]['stratum'] != stratum:
            continue
        if any(marks.get((u,m,t)) is None for u in (a,b) for m in (c.ARM,c.old.Q) for t in c.TRACKS):
            continue
        def exact(uid,method):
            return all(marks[uid,method,t][0]==cards[uid]['positions'] for t in c.TRACKS)
        assert cards[a]['task']==cards[b]['task']
        for left, lm in [('fixed',c.ARM),('adaptive',c.old.Q)]:
            for right, rm in [('fixed',c.ARM),('adaptive',c.old.Q)]:
                counts[left+'_'+right]+=int(exact(a,lm) and exact(b,rm))
        diff=int(exact(a,c.old.Q) and exact(b,c.old.Q))-int(exact(a,c.ARM) and exact(b,c.ARM))
        by_source[cards[a]['group']].append(diff)
        by_request[c.sha(cards[a]['task'])].append(diff)
    observed=registered['common_dual']['both']
    assert counts['fixed_fixed']==observed['fixed_joint'] and counts['adaptive_adaptive']==observed['qamc_joint']
    def cluster(groups):
        sums=[sum(values) for values in groups.values()]
        total=sum(sums)
        return {'clusters':len(groups),'positive':sum(x>0 for x in sums),'negative':sum(x<0 for x in sums),
                'ties':sums.count(0),'omit_one_net_range':[total-max(sums),total-min(sums)],
                'equal_weight_difference_pp':round(100*sum(sum(v)/len(v) for v in groups.values())/len(groups),2)}
    result[stratum]={'pairs':observed['pairs'],'joint_passes_ignore_then_applicable':counts,
                     'by_source':cluster(by_source),'by_task':cluster(by_request)}
print(json.dumps(result,indent=2))
