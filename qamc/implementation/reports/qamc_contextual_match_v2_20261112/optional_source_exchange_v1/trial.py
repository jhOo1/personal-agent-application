"""Exchange native grades across identical tasks with opposite optional-source roles."""
from pathlib import Path
from itertools import combinations
from collections import Counter
from runpy import run_path
import json
import sys

from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
root = research/"runs"/here.parent.name
run = root/here.name
private = run/"private"
private.mkdir(mode=0o700, parents=True, exist_ok=True)
probe = RANK["PROBE"]
read = probe.read
prev = root/"qamc_agreed_one_support_v1"
settled = read(prev/"private/SETTLED.json")
cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
bank = {}
for path in (prev/"Writer/visible").glob("*/record.json"):
    meta = read(path)
    wire = read(path.with_name("request.json"))
    assert meta["status"]=="OK" and meta["request_sha256"]==sha(wire)
    bank[sha(wire)] = wire,read(path.with_name("response.json"))["answer"]
wires, answers = {}, {}
for u,a,h in read(prev/"private/FROZEN.json")["digests"]:
    wires.setdefault(u,{})[a], answers[u,a] = bank[h]
roles = run_path(str(here.parent/"b2_diet_query_specialist_replay_v1/agreed_one_alignment.py"))["chosen_roles"](root,wires)
pairs = []
for u,v in combinations(sorted(wires),2):
    if cards[u]["task"] != cards[v]["task"] or cards[u]["sources"]==cards[v]["sources"]:
        continue
    if {roles[u][1],roles[v][1]}=={"A","B"} and wires[u]["LOCAL"]!=wires[v]["LOCAL"]:
        pairs.append((u,v) if roles[u][1]=="A" else (v,u))
assert pairs
jobs = {t:{} for t in TRACKS}
for a,b in pairs:
    for dst,src in ((a,b),(b,a)):
        for t in TRACKS:
            jobs[t][dst,src]=dict(CORE.judge_wire_for(frames["cards"][dst]["frames"][t], answers[src,"LOCAL"]),model="qwen3.8-flash")
service = read_reference()[1]
assert service==frames["service"]==read(prev/"private/FROZEN.json")["service"]
pin=dict(service=service, protocol=sha((here/"PROTOCOL.md").read_bytes()), limits={t:len(jobs[t]) for t in TRACKS},
         digests={t:sorted([dst,src,sha(w)] for (dst,src),w in jobs[t].items()) for t in TRACKS})
def score(g,t):
    return (g.get("match",{}) if t=="DetailedJudge" else g).get("matched") if g.get("status")=="OK" else None
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        dispatch = run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=run,PRIVATE=private)
        engine = dispatch(pin)
        cross = {t:{key:score(CROSS["score"](r,cards[key[0]]["positions"],t),t)
                    for key,r in engine.stage(t,jobs[t],score=True).items()} for t in TRACKS}
        rows=[]
        for a,b in pairs:
            row = {}
            for name,src,dst in (("from_ignore",a,b),("from_support",b,a)):
                row[name]=dict(home=[score(settled["grades"][t][src]["LOCAL"],t) for t in TRACKS],
                               away=[cross[t][dst,src] for t in TRACKS],
                               home_n=cards[src]["positions"],away_n=cards[dst]["positions"])
            row["furnishing"] = any(u.endswith("170973f712068b817d5a") for u in (a,b))
            rows.append(row)
        probe.freeze(private/"RESULT.json",dict(pairs=len(pairs),tasks=len(set(sum((list(p) for p in pairs),[]))),
             families=len({sha(cards[a]["task"]) for a,b in pairs}),rows=rows,dispatch=engine.stats,
             statuses=Counter(r["status"] for r in engine.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)))
print(json.dumps(read(private/"RESULT.json"),indent=2))
