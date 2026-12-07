"""Recover exact Detailed full_match fields for the registered source-balanced roster."""
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from runpy import run_path
import sys
from qamc.common import parse_object, sha

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
run = repo / "runs" / here.parent.name / here.name
assert (run / "private/RESULT.json").is_file()  # settled-study branch, no dispatch
with redirect_stdout(io.StringIO()):
    study = run_path(str(here / "trial.py"))
read = study["read"]
arms = study["arms"]
wires = study["wires"]
def receipt_index(jobs, pattern):
    found = study["cached"](jobs, pattern)
    for f in run.glob(pattern + "/visible/*/record.json"):
        rec = read(f)
        h = rec["request_sha256"]
        if h not in jobs:
            continue
        assert h not in found and rec["reference_config_sha256"] == study["service"]
        assert jobs[h] == read(f.with_name("request.json"))
        found[h] = {"status":rec["status"], "answer": read(f.with_name("response.json"))["answer"] if rec["status"]=="OK" else None}
    assert set(jobs) == set(found)
    return found

writers = receipt_index({sha(w):w for w in wires.values()}, "Writer*")
judges = {}
for uid,w in wires.items():
    c = study["cards"][uid]
    for arm,record in zip(arms,(writers[sha(w)], study["rp"][uid], study["adapter"][uid])):
        if record.get("actor_status",record.get("status")) == "OK":
            judges[uid,arm] = dict(study["CORE"].judge_wire_for(c["score_frames"]["DetailedJudge"], record["answer"]),model="qwen3.8-flash")
grades = receipt_index({sha(w):w for w in judges.values()}, "DetailedJudge*")
assert len(judges)==104
rows=[]
for uid,old in zip(wires, read(run/"private/RESULT.json")["rows"]):
    row=dict(stratum=old["stratum"],positions=old["positions"],scores={})
    for arm in arms:
        if (uid,arm) not in judges:
            row["scores"][arm]=None
            continue
        raw=grades[sha(judges[uid,arm])]
        assert raw["status"]=="OK"
        obj=parse_object(raw["answer"])
        m,n=map(int,obj["match"].split("/"))
        assert m==old["scores"][arm]["match"]
        full=obj.get("full_match")
        row["scores"][arm]=dict(m=m,n=n,full=full if type(full) is bool else None)
    rows.append(row)
print(json.dumps(sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)),indent=2))
