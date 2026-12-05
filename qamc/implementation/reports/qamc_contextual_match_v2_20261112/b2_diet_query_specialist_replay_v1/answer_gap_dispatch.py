"""Run the frozen review jobs in the original dispatcher's isolated import environment."""
import json
from pathlib import Path
from runpy import run_path
import sys

base, private = map(lambda s:Path(s).resolve(),sys.argv[1:])
sys.path.pop(0)
sys.path.insert(0,str(base/"scoped_constructive_planning_v1"))
mod = run_path(str(base/"scoped_constructive_planning_v1/study.py"))
pin, rows = json.load(sys.stdin)
jobs = {(u,a):w for u,a,w in rows}
private.mkdir(mode=0o700,parents=True,exist_ok=True)
probe = mod["PROBE"]
cls = mod["Dispatch"]
cls.__init__.__globals__.update(RUN=private.parent,PRIVATE=private)
with probe.runner_lock(private.parent/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"REVIEWS.json").exists():
        engine = cls(pin)
        replies = engine.stage("Proposal",jobs,score=False)
        probe.freeze(private/"REVIEWS.json",dict(replies=[[u,a,r] for (u,a),r in replies.items()],
                                                stats=engine.stats,ledger=engine.ledger))
