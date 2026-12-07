from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
from wide_inventory import CORE,CROSS,RANK,TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference
here=Path(__file__).resolve().parent
import subprocess
import sys
research=Path(sys.argv[1]).resolve()
payload=subprocess.run(["bash",str(here/"run.sh"),str(research),"--exchange"],check=True,capture_output=True,text=True)
exchange=json.loads(next(line.removeprefix("EXCHANGE=") for line in payload.stdout.splitlines() if line.startswith("EXCHANGE=")))
paired,cards=exchange["paired"],exchange["cards"]
assert len(paired)==2
left,right=sorted(paired,key=lambda u:paired[u][2],reverse=True)
assert cards[left]["task"]==cards[right]["task"]
root=research/"runs"/here.parent.name
dest=root/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
jobs={t:{} for t in TRACKS}
table={}
for u,v in ((left,right),(right,left)):
    cand,alt,method,pair=paired[u]
    table[method]={}
    for arm,text,own in (("incumbent",cand,pair["integrated"]),("opponent",alt,pair[method])):
        table[method][arm]=dict(own=own,cross=[])
        for track in TRACKS:
            jobs[track][v,arm]=dict(CORE.judge_wire_for(cards[v]["score_frames"][track],text),model="qwen3.8-flash")
pin=dict(service=read_reference()[1],protocol=sha((here/"PROTOCOL.md").read_bytes()),
         requests=sorted([t,u,a,sha(w)] for t,work in jobs.items() for (u,a),w in work.items()),
         limits={t:len(jobs[t]) for t in TRACKS})
assert pin["service"]==probe.read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["service"]
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        for t in TRACKS:
            results=engine.stage(t,jobs[t])
            for (v,arm),receipt in results.items():
                u=left if v==right else right
                g=CROSS["score"](receipt,cards[v]["positions"],t)
                score=(g.get("match",{}) if t=="DetailedJudge" else g).get("matched") if g.get("status")=="OK" else None
                table[paired[u][2]][arm]["cross"].append(score)
        probe.freeze(private/"RESULT.json",dict(table=table,positions={paired[u][2]:cards[u]["positions"] for u in paired},
          statuses=Counter(r["status"] for r in engine.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)))
print(json.dumps(probe.read(private/"RESULT.json"),indent=2))
