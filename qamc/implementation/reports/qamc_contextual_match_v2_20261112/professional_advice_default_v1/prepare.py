"""Generate three fresh paired writer draws at the exact changed development requests."""
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy
import sys

here = Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(here/"panel.py"))

from qamc.common import sha

from exclusion_policy import generate as original
from work_advice import generate as professional

uid, = state["changed"]
card = state["cards"][uid]
fns = {"PRIOR":original, "WORK":professional}
root = state["p"]["ROOT"]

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
out = private/"prepared.json"
value = dict(uid=uid, jobs={k[1]:v for k,v in jobs.items()}, positions=card["positions"])
if out.exists():
    assert state["read"](out)==value
else:
    out.write_text(json.dumps(value,ensure_ascii=False))
