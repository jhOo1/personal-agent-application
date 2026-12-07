"""One new Qwen writer per condition and two native-template Qwen grades."""
import json
from collections import Counter
from pathlib import Path
from runpy import run_path
import sys
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

here=Path(__file__).resolve().parent
research=Path(sys.argv[1]).resolve()
root=research/"runs"/here.parent.name
run=root/here.name
private=run/"private"
probe=RANK["PROBE"]
prepared=probe.read(private/"jobs.json")
jobs={(u,m):wire for u,pair in prepared["jobs"].items() for m,wire in pair.items()}
archive=probe.read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
cards=probe.read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
service=read_reference()[1]
assert service==archive["service"]
pin=dict(service=service,protocol=sha((here/"PROTOCOL.md").read_bytes()),
         jobs=sha([[*k,sha(v)] for k,v in jobs.items()]),limits={s:len(jobs) for s in ("Writer",*TRACKS)})
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        engine=run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=run,PRIVATE=private)
        dispatch=engine(pin)
        outputs=dispatch.stage("Writer",jobs)
        metrics={k:[] for k in jobs}
        for track in TRACKS:
            wires={k:dict(CORE.judge_wire_for(archive["cards"][k[0]]["frames"][track],v["answer"]),model="qwen3.8-flash") for k,v in outputs.items() if v["status"]=="OK"}
            scores=dispatch.stage(track,wires)
            for k in jobs:
                grade=CROSS["score"](scores[k],cards[k[0]]["positions"],track) if k in scores else {}
                value=(grade.get("match",{}) if track=="DetailedJudge" else grade) if grade.get("status")=="OK" else {}
                metrics[k].append(value.get("matched"))
        witness=next(r["query"] for r in probe.read(private/"witnesses.json") if r["key"]==148)
        rows=[dict(stratum=cards[u]["stratum"],motivating_query=cards[u]["task"]["query"]==witness,positions=cards[u]["positions"],
                   prior=metrics[u,"PRIOR"],optional=metrics[u,"OPTIONAL"]) for u in prepared["jobs"]]
        probe.freeze(private/"SETTLED.json",dict(rows=rows,groups=len(set(cards[u]["group"] for u in prepared["jobs"])),
            old_cost=prepared["old_cost"],new_cost=prepared["new_cost"],calls=len(dispatch.ledger),
            tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in dispatch.ledger),
            statuses=dict(Counter(r["status"] for r in dispatch.ledger))))
print(json.dumps(probe.read(private/"SETTLED.json"),indent=2))
