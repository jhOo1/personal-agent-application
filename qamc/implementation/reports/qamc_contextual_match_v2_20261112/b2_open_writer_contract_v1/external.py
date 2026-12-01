"""Reproduce the strongest existing RPEval writer paths on one dual-track intersection."""
from pathlib import Path
from runpy import run_path
import json

HERE=Path(__file__).resolve().parent
league=run_path(str(HERE.parent/'b2_closed_writer_regression_v1/league_rpe_compare.py'))
_,cards,scores=league['read_scores']()
base=league['private'](HERE.name,'SETTLED')
for r in base['rows']:
    uid=r['uid']
    if r['method']=='COMPACT' and uid in cards:
        scores[uid]['B2_OPEN_COMPACT']={}
        for t in league['TRACKS']:
            grade=r.get('scores',{}).get(t)
            scores[uid]['B2_OPEN_COMPACT'][t]=league['SCORE']({
                'positions':cards[uid]['positions'],'archive':{t:grade}},'archive',t)
pre=league['ALL']
sup=league['summarize'](cards,scores,[*pre,'B2_OPEN_COMPACT'])
res={'open_freeze':base['freeze'],'rows_all_methods_valid_on_both_templates':sup}
(HERE/'EXTERNAL.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n')
print(sup['tasks'],sup['positions'],{t:{a:s['match'] for a,s in arms.items()} for t,arms in sup['totals'].items()})
