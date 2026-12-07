"""Cross the two RP drafts while keeping each target's original grading frame."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import sys
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

here=Path(__file__).resolve().parent
research=Path(sys.argv[1]).resolve()
root=research/"runs"/here.parent.name
probe=RANK["PROBE"]
base=root/here.name
run=base/"cross"
private=run/"private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
archive=probe.read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
items={r["key"]:r for r in probe.read(base/"private/witnesses.json")}
assert items[129]["query"]==items[130]["query"] and items[129]["answers"]["empty"]==items[130]["answers"]["empty"]
targets={k:next(u for u in archive["cards"] if u.endswith(suffix)) for k,suffix in ((129,"implicit/115"),(130,"implicit/117"))}
service=read_reference()[1]
assert service==archive["service"]
requests={t:{(u,"CROSS"):dict(CORE.judge_wire_for(archive["cards"][u]["frames"][t],items[259-k]["answers"]["rp"]),model="qwen3.8-flash")
             for k,u in targets.items()} for t in TRACKS}
pin=dict(service=service,protocol=sha((here/"CROSS.md").read_bytes()),requests=[sha(w) for pair in requests.values() for w in pair.values()],limits={t:2 for t in TRACKS})
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        dispatch=run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=run,PRIVATE=private)
        engine=dispatch(pin)
        result={}
        for t in TRACKS:
            scores=engine.stage(t,requests[t],score=True)
            for key,u in targets.items():
                g=CROSS["score"](scores[u,"CROSS"],3,t)
                result.setdefault("privacy" if key==129 else "text",{})[t]=(g.get("match",{}) if t=="DetailedJudge" else g).get("matched") if g.get("status")=="OK" else None
        probe.freeze(private/"RESULT.json",dict(grades=result,dispatch=engine.stats,statuses=dict(Counter(r["status"] for r in engine.ledger)),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)))
print(json.dumps(probe.read(private/"RESULT.json"),indent=2))
