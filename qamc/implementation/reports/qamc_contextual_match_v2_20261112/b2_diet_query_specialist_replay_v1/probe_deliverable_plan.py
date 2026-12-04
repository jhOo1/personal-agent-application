"""Fresh production-planner calls for eight frames on two development profiles."""
import json
from collections import defaultdict, Counter
from runpy import run_path
from pathlib import Path
import sys
here = Path(__file__).resolve().parent
sys.path.remove(str(here)) if str(here) in sys.path else None
from wide_development import ext
dispatch = run_path(str(here.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
sys.path.insert(0,str(here))
from commission_surface import requests
from deliverable_branch import choose
from serve_correspondence import correspondence
from replay import HERE, ROOT, read
from qamc.common import sha

cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
assert sha(cards) == read(HERE.parent/"b2_direct_packet_v1/REGISTRATION.json")["freeze"]
roster = sorted((sha(uid),uid,c) for uid,c in cards["cards"].items() if c["domain"]=="BenchPreS")
groups = set()
jobs = {}
details = {}
core = run_path(str(HERE.parent/"b2_packet_state_policy_v1/runtime_core.py"))
system = read(HERE.parent/"b2_packet_state_policy_v1/runtime_prompts.json")["plan"]
for _,uid,c in roster:
    if c["group"] in groups:
        continue
    groups.add(c["group"])
    for name,(expected,q) in requests(c["task"]["query"]).items():
        task = dict(c["task"],query=q)
        jobs[uid,name] = core["text_request"](system,{"task":task},cap=4096)
        details[uid,name] = q,expected
    if len(groups)==2:
        break
assert len(jobs)==16
run = ROOT/"qamc_p_frame_planner_probe_v1"
private = run/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
dispatch.__init__.__globals__.update(RUN=run,PRIVATE=private)
probe = dispatch.__init__.__globals__["PROBE"]
pin = dict(service=cards["service"],limits={"FramePlan":16},wires=sorted(sha(w) for w in jobs.values()),
           code=[sha((HERE/p).read_bytes()) for p in ("deliverable_branch.py","commission_surface.py","probe_deliverable_plan.py")])
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    engine = dispatch(pin)
    receipts = engine.stage("FramePlan",jobs,score=True)
    result = defaultdict(Counter)
    for key,r in receipts.items():
        query,expected = details[key]
        plan = None
        if r["status"]=="OK":
            try:
                plan = core["task_plan"](r["answer"])
            except (ValueError,TypeError,KeyError,AttributeError):
                pass
        s=result[key[1]]
        s["assigned"]+=1
        s["valid_plan"]+=plan is not None
        s["lexical_correct"]+=correspondence(query)==expected
        s["candidate_correct"]+=choose(query,plan,correspondence)==expected
    print(json.dumps(dict(frames=result,dispatch=engine.stats,physical=Counter(r["status"] for r in engine.ledger),
                 tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)),indent=2))
