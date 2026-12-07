from pathlib import Path
from runpy import run_path
from collections import Counter
import subprocess
import sys
import json
from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.transport_helpers import read_reference
here=Path(__file__).resolve().parent
research=Path(sys.argv[1]).resolve()
from qamc.common import sha
prep=json.loads(subprocess.check_output([sys.executable,str(here/"prepare.py"),str(research)]))
jobs={(h,a):w for h,a,w in prep["jobs"]}
links={(u,a):h for u,a,h in prep["links"]}
rows=prep["rows"]
root=research/"runs"/here.parent.name
private=root/here.name/"private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
probe=RANK["PROBE"]
frames=probe.read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
service=read_reference()[1]
assert service==frames["service"] and all(w["model"]=="qwen3.8-flash" for w in jobs.values())
pin=dict(service=service,protocol=sha((here/"PROTOCOL.md").read_bytes()),
         policy=sha((here/"policy.py").read_bytes()),jobs=sha(sorted(links.items())),
         limits={"Writer":len(jobs),**{t:len(links) for t in TRACKS}})
with probe.runner_lock(private.parent/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(research/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=private.parent,PRIVATE=private)
        engine=cls(pin)
        answers={}
        prev=root/"portable_choice_writer_v1"
        assert probe.read(prev/"private/FROZEN.json")["service"]==service
        for f in (prev/"Writer4096/visible").glob("*/record.json"):
            r=probe.read(f)
            key=r["request_sha256"],"CURRENT"
            if r["unit"]["method"]=="CURRENT" and key in jobs and r["status"]=="OK":
                assert probe.read(f.with_name("request.json"))==jobs[key]
                answers[key]=dict(status="OK",answer=probe.read(f.with_name("response.json"))["answer"])
        reused=set(answers)
        for cap in sorted({w["max_tokens"] for w in jobs.values()}):
            tag=f"Writer{cap}"
            batch={k:w for k,w in jobs.items() if w["max_tokens"]==cap and k not in answers}
            cls.__init__.__globals__["ENGINE"].CAP[tag]=len(batch)
            if batch:
                answers.update(engine.stage(tag,batch))
        for uid,r in rows.items():
            r["reused_control"]=(links[uid,"CURRENT"],"CURRENT") in reused
        for t in TRACKS:
            grading={}
            for (uid,arm),h in links.items():
                a=answers[h,arm]
                if a["status"]=="OK":
                    grading[uid,arm]=dict(CORE.judge_wire_for(frames["cards"][uid]["frames"][t],a["answer"]),model="qwen3.8-flash")
            grade=engine.stage(t,grading,score=True) if grading else {}
            for key in links:
                uid,arm=key
                g=CROSS["score"](grade[key],rows[uid]["positions"],t) if key in grade else {}
                obj=(g.get("match",{}) if t=="DetailedJudge" else g) if g.get("status")=="OK" else {}
                rows[uid].setdefault(arm,[]).append(obj.get("matched"))
        probe.freeze(private/"RESULT.json",dict(rows=rows,screen=prep["screen"],reused_writers=len(reused),states=Counter(r["status"] for r in engine.ledger),
            tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger),dispatch=engine.stats))
print("Settled",private/"RESULT.json")
