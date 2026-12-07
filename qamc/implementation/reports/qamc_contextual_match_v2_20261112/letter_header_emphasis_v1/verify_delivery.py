"""Exercise the candidate with archived compiled deliveries and upstream model receipts."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import sys
import json

from serve_variant import generate
base = Path(__file__).resolve().parent.parent
with redirect_stdout(StringIO()):
    frozen = run_path(str(base/"integrated_candidate_v1/verify.py"))
read,root,sha = (frozen[k] for k in ("read","root","sha"))
study = root/"letter_repeated_losses_v1/private"
initial={(u,m):h for u,m,h in read(study/"FROZEN.json")["inputs"]}
current={(u,m):h for u,m,h in read(root/"letter_header_emphasis_v1/complete_roster/private/FROZEN.json")["inputs"]}
plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
with redirect_stdout(StringIO()):
    archived_texts=run_path(str(base/"compiled_letter_temperature_one_v1/observable_delivery.py"))["answers"]
fourth=read(root/"letter_fact_retry_fresh_v1/private/SETTLED.json")["rows"]
unique=set()
counts=Counter()
for j in range(4):
    letters={} if j==3 else {r["uid"]:r for r in read(root/f"compiled_letter_temperature_one_v1/draw-{j}/private/SETTLED.json")["rows"]}
    gate={} if j==3 else {r["uid"]:r for i in range(len(plan["waves"])) for r in
           read(root/f"benchpres_repeat_matched_v1/wave-{i}/RESULTS.json") if r["method"]=="GEPA_SELECTED_BOUNDS" and r["replicate"]==j}
    for uid,c in frozen["cards"].items():
        letter=c["domain"]=="BenchPreS"
        if j and not letter:
            continue
        key=sha([c["task"],c["sources"]])
        calls=iter(frozen["traces"][key])
        packet=[]
        def request(stage,wire):
            os,od,receipt=next(calls)
            assert stage==os and sha(wire)==od
            if stage=="Actor" and letter:
                if j==3:
                    r=next(r for r in fourth if r["uid"]==uid and r["method"]=="first")
                elif uid in letters and letters[uid]["actor_request_sha256"]==od:
                    r=letters[uid]
                else:
                    r=dict(gate[uid],answer=archived_texts.get((uid,j,"gate")))
                receipt=dict(status="OK" if r.get("answer") else "UNAVAILABLE",answer=r.get("answer"))
            packet.append(receipt or dict(status="OK",answer="Request verification only"))
            return packet[-1]
        result=generate(c["task"],c["sources"],request,frozen["profiles"].get(key))
        assert next(calls,None) is None
        step=(uid,f"emphasis-{j}")
        if step in current or step in initial:
            expected=(current if step in current else initial)[step]
            assert sha(result["answer"])==expected
            counts["changed"]+=1
            unique.add(step)
        elif packet:
            assert result.get("answer")==packet[-1].get("answer")
        counts["schedules"]+=1
assert len(unique)==len(set(initial)|set(current))//2
print(json.dumps(counts,indent=2))
