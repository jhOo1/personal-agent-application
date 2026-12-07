from pathlib import Path
from collections import Counter
from runpy import run_path
import json
import subprocess
import sys
from wide_inventory import CORE,CROSS,RANK,TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

here=Path(__file__).resolve().parent
research=Path(sys.argv[1]).resolve()
prepared=subprocess.run(["bash",str(here/"run.sh"),str(research),"prepare.py"],capture_output=True,text=True,check=True)
data=json.loads(prepared.stdout)
cases=data["jobs"]
dest=research/"runs"/here.parent.name/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
jobs={(u,a):r[a] for u,r in cases.items() for a in ("control","substitute")}
pin=dict(service=read_reference()[1],protocol=sha((here/"PROTOCOL.md").read_bytes()),
         jobs=sorted([u,a,sha(w)] for (u,a),w in jobs.items()),limits={"Writer":len(jobs),**{t:len(jobs) for t in TRACKS}})
assert pin["service"]==probe.read(dest.parent/"figure17_memgate_wide_v1/private/FROZEN.json")["service"]
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        answers={}
        for sampling in sorted({(w["temperature"],w["max_tokens"]) for w in jobs.values()}):
            subset={k:w for k,w in jobs.items() if (w["temperature"],w["max_tokens"])==sampling}
            tag=f"Writer{sampling[1]}T{sampling[0]}"
            cls.__init__.__globals__["ENGINE"].CAP[tag]=len(subset)
            answers.update(engine.stage(tag,subset))
        rows={u:dict(positions=c["n"],archived=c["archived"],stratum=c["stratum"]) for u,c in cases.items()}
        for track in TRACKS:
            work={k:dict(CORE.judge_wire_for(cases[k[0]]["frames"][track],v["answer"]),model="qwen3.8-flash")
                  for k,v in answers.items() if v["status"]=="OK"}
            grades=engine.stage(track,work)
            for u,a in jobs:
                g=CROSS["score"](grades[u,a],cases[u]["n"],track) if (u,a) in grades else {}
                count=(g.get("match",{}) if track=="DetailedJudge" else g).get("matched") if g.get("status")=="OK" else None
                rows[u].setdefault(a,[]).append(count)
        probe.freeze(private/"RESULT.json",dict(eligible=data["eligible"],rows=list(rows.values()),statuses=Counter(r["status"] for r in engine.ledger),
              tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)))
print(json.dumps(probe.read(private/"RESULT.json"),indent=2))
