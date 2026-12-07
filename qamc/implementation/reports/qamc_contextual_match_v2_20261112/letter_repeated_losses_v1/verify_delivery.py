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
changes = {(u,m):h for u,m,h in read(study/"FROZEN.json")["inputs"]}
observed = set()
counts = Counter()
for draw in range(3):
    letters = {r["uid"]:r for r in read(root/f"compiled_letter_temperature_one_v1/draw-{draw}/private/SETTLED.json")["rows"]}
    for uid,c in frozen["cards"].items():
        if draw and c["domain"]!="BenchPreS":
            continue
        key=sha([c["task"],c["sources"]])
        calls=iter(frozen["traces"][key])
        packet=[]
        def request(stage,wire):
            old_stage,old_digest,receipt=next(calls)
            assert stage==old_stage and sha(wire)==old_digest
            if stage=="Actor" and uid in letters and letters[uid]["actor_request_sha256"]==old_digest:
                r=letters[uid]
                receipt=dict(status=r["actor_status"],answer=r["answer"])
            packet.append(receipt or dict(status="OK",answer="Request verification only"))
            return packet[-1]
        result=generate(c["task"],c["sources"],request,frozen["profiles"].get(key))
        assert next(calls,None) is None
        if (uid,f"emphasis-{draw}") in changes:
            assert sha(packet[-1]["answer"])==changes[uid,f"plain-{draw}"]
            assert sha(result["answer"])==changes[uid,f"emphasis-{draw}"]
            observed.add((uid,f"emphasis-{draw}"))
            counts["changed"]+=1
        elif packet and result.get("answer")!=packet[-1].get("answer"):
            raise ValueError("Unregistered change in terminal delivery")
        counts["schedules"]+=1
assert len(observed)*2==len(changes)
print(json.dumps(counts,indent=2))
