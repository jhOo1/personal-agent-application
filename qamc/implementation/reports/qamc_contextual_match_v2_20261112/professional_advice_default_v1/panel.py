"""Score the deployed branch only where its exact archived writer request is observed."""
import os
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
parent = here.parent
research = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(parent/"source_exclusion_rescue_v1"))
with redirect_stdout(io.StringIO()):
    previous = runpy.run_path(str(parent/"source_exclusion_rescue_v1/panel.py"))
p = previous["p"]
from work_advice import generate, triggered
new = {}
cost = p["measure"](generate, terminal=new)
old = previous["terminal"]
changed = {u for u in old if old[u] != new[u]}
assert new.keys() == old.keys()
read = p["read"]
cards = read(p["ROOT"]/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
launcher = research/"reports"/parent.name/"b2_fixed_answer_siblings_v1/run.sh"
script = launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
assert "shared_scope_empty_receipts.py" in script
# Preserve the original launcher import order while executing its alternate entry.
script = script.replace('-B "$script" "$@"', '-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script" "$@"')
env = {k:v for k,v in os.environ.items() if k != "PYTHONPATH"}
empty = json.loads(subprocess.check_output(["bash","-c",script,str(launcher)],text=True,env=env))
scores = read(parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
index = {(r["task"],r["task_history"]):r for r in scores}
family, history, result, totals = {}, {}, [], [0,0]
eligible = [u for u,c in cards.items() if c["sources"] and triggered(c["task"])]
assert changed <= set(eligible)
narrow_receipts = {}
for folder in ("dominant_packet_contrast_v1","dominant_packet_remainder_v1"):
    narrow_receipts.update(p["wave"](folder)[1])
for u,c in sorted(cards.items()):
    if c["domain"] != "RPEval":
        assert u not in changed
        continue
    f = family.setdefault(json.dumps(c["task"],sort_keys=True),len(family)+1)
    h = history.setdefault(json.dumps([c["task"],c["sources"]],sort_keys=True),len(history)+1)
    r = index[f,h]
    assert (c["positions"],c["stratum"]) == (r["positions"],r["stratum"])
    if u not in eligible:
        continue
    assert new[u][1] == empty[u][0]
    if u not in changed:
        continue
    base = r["scores"]["old"]
    if u in previous["choices"]:
        base = p["rows"][u]["restore"]
    elif u in p["original"] and p["old"][u][1] == narrow_receipts.get((u,"NARROW")):
        base = p["original"][u]["narrow"]
    after = r["scores"]["empty"]
    diff = [b-a for a,b in zip(base,after,strict=True)]
    totals = [a+b for a,b in zip(totals,diff)]
    result.append(dict(family=f,group=r["group"],stratum=c["stratum"],positions=c["positions"],old=base,new=after))
print(json.dumps(dict(eligible=len(eligible),changed=len(changed),delta=totals,rows=result,
                      panel=[previous["out"]["tracks"][t]["operational"][0]+totals[j] for j,t in enumerate(("detailed","figure14"))],
                      before_calls=previous["cost"]["total_calls"],after_calls=cost["total_calls"]),indent=2))
