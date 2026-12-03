"""Count development outcome patterns, keeping correct actions unresolved."""
from collections import Counter
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_diet_query_specialist_replay_v1'))
from replay import ROOT,read,load_panel
cards,grades,common,diet,_=load_panel()
old=read(ROOT/'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')['scores']
pool=[u for u in grades if u not in diet and cards[u]['stratum']!='all_A']
counts=Counter()
for u in pool:
    v=[old[u]['base'].get(t) for t in ('DetailedJudge','Figure14Judge')]
    if u not in common or not all(v):
        counts['missing']+=1
        continue
    bits=[all(x['exact'] for x in v)]
    bits.extend(grades[u][m]==[cards[u]['positions']]*2 for m in ('current','specialist'))
    counts[''.join('1' if b else '0' for b in bits)]+=1
print(json.dumps({'allocated':len(pool),'order':['ordinary','compact','specialist'],'outcomes':counts},
                 sort_keys=True,indent=2))
