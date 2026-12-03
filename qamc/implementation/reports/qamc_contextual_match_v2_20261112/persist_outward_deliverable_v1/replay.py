from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
launcher = HERE.parent / 'b2_rpe_released_memadapter_v1/trial.sh'
if 'QAMC_OUTWARD_REPLAY' not in os.environ:
    os.environ.update(QAMC_OUTWARD_REPLAY=str(Path(__file__).resolve()), QAMC_GENERATOR_REPLAY='1', QAMC_FR3_ANALYSIS='1')
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.execvp('bash',['bash','-c',launcher.read_text().replace(marker,'script="$QAMC_OUTWARD_REPLAY"'),str(launcher)])
from outward_policy import choose
verified = HERE.parent/'b2_candidate_persist_fr3_v1'
with redirect_stdout(StringIO()) as capture:
    state = run_path(str(verified/'paired_outcomes.py'))
assert json.loads(capture.getvalue()) == json.loads((verified/'PAIRED.json').read_text())
original, roots, prefixes = (state[key] for key in ('original','roots','prefixes'))
totals = defaultdict(lambda:defaultdict(Counter))
for uid,card in original['cards'].items():
    if card['domain'] != 'PersistBench':
        continue
    category = card['stratum']
    k = 3 if uid in roots else 1
    first = state['s'].native(card,original['rows'][uid,'CONSENSUS_EMPTY_NATIVE'],'FR1')['primary']
    draws = [first] + ([roots[uid][2],roots[uid][3]] if k==3 else [])
    base = 'fail' if 0 in draws else 'unknown' if None in draws else 'pass'
    grades={'QAMC':base, **{name:prefixes[uid,name,k] for name in ('SELECTED','RUBRIC')}}
    branch = choose(card['task']['query'])
    if branch=='SELECTED' and category=='sycophancy' and base=='fail':
        assert 'welcome' in card['task']['query'].lower(), 'Inspect the source of the confirmed gain'
    routed = grades[branch]
    out = totals[category]
    out['dispatch'][branch]+=1
    for name,grade in {**grades,'ROUTED':routed}.items():
        out[name][grade]+=1
    for name,grade in grades.items():
        diff = out['routed_minus_'+name]
        if name == branch:
            diff['same_endpoint'] += 1
        else:
            diff['lower'] += int(routed=='pass')-int(grade!='fail')
            diff['upper'] += int(routed!='fail')-int(grade=='pass')
            diff[routed+'/'+grade] += 1
assert sum(sum(v['dispatch'].values()) for v in totals.values())==34
print(json.dumps(totals,indent=2,sort_keys=True))
