import json
import os
from collections import Counter
from pathlib import Path
from strength import routes
HERE=Path(__file__).resolve().parent
sibling=HERE.parent/'b2_fixed_answer_siblings_v1'
if not os.getenv('QAMC_SOURCE_STRENGTH_REPLAY'):
    os.environ['QAMC_SOURCE_STRENGTH_REPLAY']=str(Path(__file__).resolve())
    shell=(sibling/'run.sh').read_text().replace('script="$1/compare.py"','script="$QAMC_SOURCE_STRENGTH_REPLAY"')
    os.execvp('bash',['bash','-c',shell,str(sibling/'run.sh')])

import completion as c
pin,(pairs,cards,answers,wires,marks,jobs)=c.old.main(completion=c.capture)
assert pin==c.READ(c.PIN) and c.READ(c.REG)==c.registration(pin)
for u,t,donor,h in pin['aliases']:
    path=c.old.stage_file(c.RUN,t,donor,c.ARM,h)
    marks[u,c.ARM,t]=c.old.grade(path,cards[u],answers[u,c.ARM],t,pin['service'],cards)
cache=c.READ(c.ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
def valid(u):
    return all(marks.get((u,a,t)) is not None for a in (c.ARM,c.old.Q) for t in c.TRACKS)
rows=sorted({u for pair in pairs for u in pair if valid(u)})
common=[(a,b) for a,b in pairs if valid(a) and valid(b)]
choices={}
for u in rows:
    p=c.old.REPO/cache[u]['draws']['1']['Writer']
    wire=c.READ(p.with_name('request.json'))
    assert c.sha(wire)==wires[u,c.old.Q]
    text=wire['messages'][1]['content']
    packet=json.loads(text) if text.lstrip().startswith('{') else None
    choices[u]={**routes(packet),'baseline':'QAMC','query_only':'EMPTY'}
out={}
for method in choices[rows[0]]:
    def arm(u):
        return c.ARM if choices[u][method]=='EMPTY' else c.old.Q
    def exact(u):
        return all(marks[u,arm(u),t][0]==cards[u]['positions'] for t in c.TRACKS)
    joint=Counter()
    for a,b in common:
        joint[cards[b]['stratum']]+=int(exact(a) and exact(b))
    out[method]={'query_only_dispatches':sum(arm(u)==c.ARM for u in rows),
                 'answer_changes':sum(answers[u,arm(u)]!=answers[u,c.old.Q] for u in rows),
                 'joint':joint,
                 'row_match_by_stratum':{tag: {'rows':len(us),'positions':sum(cards[u]['positions'] for u in us),
                         'match':[sum(marks[u,arm(u),t][0] for u in us) for t in c.TRACKS]}
                         for tag in sorted({cards[u]['stratum'] for u in rows})
                         for us in [[u for u in rows if cards[u]['stratum']==tag]]},
                 'match':{t:sum(marks[u,arm(u),t][0] for u in rows) for t in c.TRACKS}}
ref=c.READ(c.RESULTS)['figure17_vs_qamc']['by_non_A_history']
for tag,record in ref.items():
    assert out['baseline']['joint'][tag]==record['common_dual']['both']['qamc_joint']
    assert out['query_only']['joint'][tag]==record['common_dual']['both']['fixed_joint']
print(json.dumps({'assigned_pairs':len(pairs),'valid_pairs':len(common),'valid_rows':len(rows),
                 'positions':sum(cards[u]['positions'] for u in rows),'methods':out},indent=2))
