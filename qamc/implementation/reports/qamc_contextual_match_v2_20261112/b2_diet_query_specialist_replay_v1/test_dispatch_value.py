"""Counterfactual fixed-specialist generation on all bypassed development requests."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys

here = Path(__file__).resolve().parent
# The archived evaluators have sibling modules with identical import names.
# Keep their import paths isolated while comparing only content digests.
if "--grounded" in sys.argv:
    uids=json.load(sys.stdin)
    with redirect_stdout(StringIO()):
        sys.path.insert(0,str(here.parent / "b2_packet_writer_cross_v1"))
        import grounded_replay as g
    records={}
    for uid in uids:
        c=g.cards[uid]
        def request(stage, wire):
            path=g.trace.REPO / g.cache[uid]["draws"]["1"][stage]
            if g.READ(path.with_name("request.json"))!=wire:
                assert stage=="Writer" and uid in g.selected and g.sha(wire)==g.altered[uid]
                h=g.altered[uid]
                path=(g.trace.REPO/g.pin["refs"][h] if h in g.pin["refs"] else
                      g.trace.stage_file(g.RUN,"Writer",uid,"DEPLOY",h))
            state, answer=g.stage_receipt(stage,path,wire,g.pin["service"],g.cards)
            if stage=="Writer":
                wires.append(wire)
            return {"status":state,"answer":answer}
        wires=[]
        actual=g.generate_grounded(c["task"],c["sources"],request)
        assert actual["status"]=="OK" and len(wires)==1
        records[uid]=[g.sha(wires[0]),g.sha(actual["answer"])]
    print(json.dumps(records))
    sys.exit(0)

import subprocess
with redirect_stdout(StringIO()):
    replay=run_path(str(here/"verify_cold.py"),init_globals={"BYPASS_ONLY":True})
uids=sorted(replay["deliveries"].keys() | replay["unmatched"])
assert len(uids)==6
records=json.loads(subprocess.run([sys.executable,__file__,"--grounded"], input=json.dumps(uids),
                    capture_output=True,text=True,check=True).stdout)
sha=replay["sha"]
out=[]
for uid in uids:
    fixed=replay["deliveries"].get(uid)
    item={"same_writer":records[uid][0]==sha(fixed[0] if fixed else replay["missing_wires"][uid]),
          "same_answer":records[uid][1]==sha(fixed[1]) if fixed else None}
    out.append(item)
print(json.dumps({"bypassed":len(out),"fixed_replay":dict(replay["n"]),
                  "same_writer":sum(x["same_writer"] for x in out),
                  "same_answer":sum(x["same_answer"] is True for x in out),
                  "unknown_answer":sum(x["same_answer"] is None for x in out)},indent=2))
