"""Dispatch independent paired samples without coalescing identical writer prompts."""
from collections import Counter
from pathlib import Path
import json
import runpy
import sys
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
root = research/"runs"/here.parent.name
base = root/here.name
draw = int(sys.argv[2] or 0)
assert draw in (0,1,2)
run = base if draw == 0 else base / f"draw_{draw}"
private = run/"private"
probe = RANK["PROBE"]
private.mkdir(mode=0o700, parents=True, exist_ok=True)
prepared = probe.read(base/"private/prepared.json")
uid = prepared["uid"]
jobs = {(uid,label):wire for label,wire in prepared["jobs"].items() if draw == 0 or label.startswith(f"{draw}_")}
archive = probe.read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
assert read_reference()[1] == archive["service"]

pin = dict(service=archive["service"], protocol=sha((here/"REPEAT.md").read_bytes()),
           jobs=sha([[*k,sha(v)] for k,v in jobs.items()]),limits={s:6 for s in ("Writer",*TRACKS)})
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        engine = runpy.run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=run,PRIVATE=private)
        dispatch = engine(pin)
        stage = engine.__init__.__globals__["ENGINE"].stage
        outputs = stage("Writer",jobs,dispatch.identity,True,dispatch.ledger)
        metrics = {k:[] for k in jobs}
        for track in TRACKS:
            wires = {k:dict(CORE.judge_wire_for(archive["cards"][uid]["frames"][track],v["answer"]),model="qwen3.8-flash")
                     for k,v in outputs.items() if v["status"]=="OK"}
            scores = stage(track,wires,dispatch.identity,True,dispatch.ledger) if wires else {}
            for k in jobs:
                grade = CROSS["score"](scores[k],prepared["positions"],track) if k in scores else {}
                value = (grade.get("match",{}) if track=="DetailedJudge" else grade) if grade.get("status")=="OK" else {}
                metrics[k].append(value.get("matched"))
        probe.freeze(private/"SETTLED.json",dict(rows={k[1]:v for k,v in metrics.items()},positions=prepared["positions"],
                     calls=len(dispatch.ledger),statuses=dict(Counter(r["status"] for r in dispatch.ledger)),
                     tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in dispatch.ledger)))
# The legacy dispatch also coalesces repetitions internally. Validate physical receipts.
settled = probe.read(private/"SETTLED.json")
physical = [entry["unit"]["method"] for entry in probe.read(private/"Writer_MANIFEST.json")["units"]]
assert set(physical) == {f"{draw}_PRIOR", f"{draw}_WORK"}
print(json.dumps(dict(settled,rows={key:settled["rows"][key] for key in physical}),indent=2))
