"""Join both masked judgments to existing grades and publish only anonymous cells."""
import json
from pathlib import Path
import subprocess
import sys
from qamc.common import parse_object

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
root=repo/"runs"/here.parent.name
wires=json.loads(subprocess.check_output(["bash",str(here/"run.sh"),str(repo),"prepare.py"]))
old=json.loads((root/here.name/"private/RESULT.json").read_bytes())["rows"]
assert len(old)==len(wires)==35
views={}
for p in (root/"source_balanced_task_only_v1_stream").glob("Delivery/visible/*/record.json"):
    rec=json.loads(p.read_bytes())
    unit=rec["unit"]
    order=unit["method"]
    value=None
    if rec["status"]=="OK":
        reply=json.loads(p.with_name("response.json").read_bytes())["answer"]
        try:
            value=parse_object(reply)["winner"]
        except (ValueError,KeyError,TypeError):
            pass
    choices=("qamc","rp") if order=="forward" else ("rp","qamc")
    views[unit["root_id"],order]={"first":choices[0],"second":choices[1],"tie":"tie"}.get(value)
assert len(views)==42
rows=[]
for uid,r in zip(wires,old):
    if r["stratum"]!="all_A":
        continue
    a,b=[views[uid,o] for o in ("forward","reverse")]
    s=r["scores"]
    rows.append(dict(delivery="missing" if None in (a,b) else a if a==b else "disagree",
                     forward=a,reverse=b,positions=r["positions"],
                     match_delta=s["qamc"]["match"]-s["rp"]["match"],
                     raw_judge_delta=s["qamc"]["short"]["Judge"]-s["rp"]["short"]["Judge"]))
assert len(rows)==21
print(json.dumps(sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),indent=2))
