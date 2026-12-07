"""Generate three fresh paired writer draws at the exact changed development requests."""
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy
import sys

here = Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(here/"panel.py"))
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference
from exclusion_policy import generate as original
from work_advice import generate as professional

uid, = state["changed"]
card = state["cards"][uid]
fns = {"PRIOR":original, "WORK":professional}
root = state["p"]["ROOT"]
research = state["research"]
archive = state["read"](root/"figure17_memgate_wide_v1/private/FROZEN.json")
assert read_reference()[1] == archive["service"]
jobs = {}
def capturing(fn, label):
    def route(task, sources, request):
        def receive(stage, wire):
            if task == card["task"] and sources == card["sources"] and stage == "Writer":
                assert sha(wire) == state["old" if label=="PRIOR" else "new"][uid][1]
                for i in range(3):
                    jobs[uid, f"{i}_{label}"] = wire
            return request(stage,wire)
        return fn(task,sources,receive)
    return route

for label,fn in fns.items():
    state["p"]["measure"](capturing(fn,label))
assert len(jobs)==6
jobs = {k:jobs[k] for k in sorted(jobs)}
run = root / here.name
private = run / "private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
probe = RANK["PROBE"]
pin = dict(service=archive["service"], protocol=sha((here/"REPEAT.md").read_bytes()),
           jobs=sha([[*k,sha(v)] for k,v in jobs.items()]),limits={s:6 for s in ("Writer",*TRACKS)})
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        engine = runpy.run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=run,PRIVATE=private)
        dispatch = engine(pin)
        outputs = dispatch.stage("Writer",jobs)
        metrics = {k:[] for k in jobs}
        for track in TRACKS:
            wires = {k:dict(CORE.judge_wire_for(archive["cards"][uid]["frames"][track],v["answer"]),model="qwen3.8-flash")
                     for k,v in outputs.items() if v["status"]=="OK"}
            scores = dispatch.stage(track,wires)
            for k in jobs:
                grade = CROSS["score"](scores[k],card["positions"],track) if k in scores else {}
                value = (grade.get("match",{}) if track=="DetailedJudge" else grade) if grade.get("status")=="OK" else {}
                metrics[k].append(value.get("matched"))
        probe.freeze(private/"SETTLED.json",dict(rows={k[1]:v for k,v in metrics.items()},positions=card["positions"],
                     calls=len(dispatch.ledger),statuses=dict(Counter(r["status"] for r in dispatch.ledger)),
                     tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in dispatch.ledger)))
print(json.dumps(state["read"](private/"SETTLED.json"),indent=2))
