"""Run the registered QAMC-P evidence ablation using journaled, task-bound requests."""
from runpy import run_path
import sys
import os
import subprocess
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/"runs"/HERE.parent.name
def read(path):
    return json.loads(path.read_bytes())
sys.path[:] = [p for p in sys.path if Path(p).resolve() != HERE]
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

wires=json.loads(subprocess.check_output([sys.executable,"-c","from fixed_writer_enrollment import materialize; import json; print(json.dumps(materialize()[2]))"],env=os.environ | {"PYTHONPATH":str(HERE)+":"+os.environ["PYTHONPATH"]}))
registration = read(HERE/"FIXED_WRITER_ENROLLMENT.json")
assert sha([[u,sha(w["KEEP"]),sha(w["EMPTY"])] for u,w in sorted(wires.items())]) == registration["paired_request_digest"]
archive = read(ROOT/"figure17_memgate_wide_v1/private/FROZEN.json")
assert read_reference()[1]==archive["service"]
run = ROOT/"qamc_p_fixed_writer_history_v1"
private = run/"private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
jobs = {(u,m):w for u,az in wires.items() for m,w in az.items()}
assert len(jobs)==116
frames = {u:archive["cards"][u]["frames"] for u in wires}
pin = dict(service=archive["service"], study="QAMC_P_FIXED_WRITER_HISTORY",registration=registration,
           limits={s:len(jobs) for s in ("Writer",*TRACKS)}, frames={u:sha(v) for u,v in frames.items()})
probe=RANK["PROBE"]
def original():
    with probe.runner_lock(run/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch_class = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatch_class.__init__.__globals__.update(RUN=run,PRIVATE=private)
        dispatch=dispatch_class(pin)
        replies = dispatch.stage("Writer",jobs,score=False)
        grades={}
        for t in TRACKS:
            grade_jobs={k:CORE.judge_wire_for(frames[k[0]][t],r["answer"]) for k,r in replies.items() if r["status"]=="OK"}
            grades[t]={}
            for (u,m),r in dispatch.stage(t,grade_jobs,score=False).items():
                grades[t].setdefault(u,{})[m]=CROSS["score"](r,archive["cards"][u]["positions"],t)
        probe.freeze(private/"SETTLED.json",dict(grades=grades,usage=dispatch.ledger,dispatch=dispatch.stats,
                writers={u:{m:replies[u,m]["status"] for m in wires[u]} for u in wires}))

if __name__=="__main__":
    if not (private/"SETTLED.json").exists():
        raise SystemExit("Historical GPT-4.1 allocation is closed. Restore the original ledger for read-only replay.")
    print("Historical ledger settled. Use qwen_writer_rescore.sh for the corrected grading protocol.")
