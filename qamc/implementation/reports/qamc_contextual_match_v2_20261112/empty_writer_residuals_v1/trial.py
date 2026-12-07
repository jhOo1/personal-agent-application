"""Replay the deployed endpoint, sharing the same draw for identical visible requests."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

from practice import adapt
from qamc.common import sha

here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.transport_helpers import read_reference
root = research/"runs"/here.parent.name
run = root/here.name
private = run/"private"
probe = RANK["PROBE"]
frames = probe.read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
data=probe.read(private/"practice_jobs.json")
jobs={(h,m):w for h,m,w in data["jobs"]}
links={(u,m):h for u,m,h in data["links"]}
queries=data["queries"]
service = read_reference()[1]
assert service == frames["service"]
pin = dict(service=service,protocol=sha((here/"PROTOCOL.md").read_bytes()),
           policy=sha((here/"practice.py").read_bytes()), jobs=sha(sorted(links.items())),
           limits={"Writer":len(jobs), **{t:len(links) for t in TRACKS}})
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"practice_results.json").exists():
        dispatch = run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=run,PRIVATE=private)
        engine = dispatch(pin)
        answers = {}
        transport = dispatch.__init__.__globals__["ENGINE"]
        for cap in sorted({w["max_tokens"] for w in jobs.values()}):
            batch = {k:w for k,w in jobs.items() if w["max_tokens"] == cap}
            tag = f"Writer{cap}"
            transport.CAP[tag] = len(batch)
            answers.update(engine.stage(tag,batch))
        rows = {u:{"motivating":"韩国参加朋友婚礼" in q,"positions":data["positions"][u]} for u,q in queries.items()}
        for t in TRACKS:
            wires = {}
            for k,h in links.items():
                ans = answers[h,k[1]]
                if ans["status"]=="OK":
                    wires[k]=dict(CORE.judge_wire_for(frames["cards"][k[0]]["frames"][t],ans["answer"]),model="qwen3.8-flash")
            grades = engine.stage(t,wires) if wires else {}
            for k in links:
                grade=CROSS["score"](grades[k],rows[k[0]]["positions"],t) if k in grades else {}
                value=(grade.get("match",{}) if t=="DetailedJudge" else grade) if grade.get("status")=="OK" else {}
                rows[k[0]].setdefault(k[1],[]).append(value.get("matched"))
        result=dict(tasks=len(queries),distinct_queries=len(set(queries.values())),writer_wires=len(jobs),rows=list(rows.values()),
                    statuses=dict(Counter(r["status"] for r in engine.ledger)),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger))
        probe.freeze(private/"practice_results.json",result)
print(json.dumps(probe.read(private/"practice_results.json"),indent=2))
