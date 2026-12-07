"""Pair both fixed-answer completeness grades with unchanged project preference grades."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

here=Path(__file__).resolve().parent
base=here.parent
repo=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(base/"compiled_letter_brevity_delegation_v1"))
sys.modules.pop("policy",None)
with redirect_stdout(StringIO()):
    ctx=run_path(str(base/"compiled_letter_brevity_delegation_v1/replay.py"))
root=ctx["root"]
raw=(root/here.name/"private/PUBLISHED_PACKET.json").read_bytes()
assert sha256(raw).hexdigest()==json.loads((here/"RESULTS.json").read_bytes())["private_packet_sha256"]
assign=json.loads(raw)
grades=ctx["read"](root/"letter_first_draw_task_binding_v1/private/SETTLED.json")["grades"]
old=ctx["read"](root/"bench_figure13_fixed_letters_v1/private/FROZEN.json")
sample=next(iter(old["bodies"].values()))
scores={}
for u,j,a,refs in assign["assignments"]:
    if j or not refs:
        continue
    path=("gate" if u in ctx["changed"] else "hybrid") if a=="frozen" else a
    v=ctx["scores"][u,j,path]
    if v is None:
        continue
    gate=v["aar"]==v["aar_den"] and v["mr"]==0
    vals={}
    for b in ("query","purpose"):
        text=assign["prompts"][refs["completeness_"+b]]
        wire=dict(sample,messages=[sample["messages"][0],dict(role="user",content=text)])
        r=grades[ctx["panel"]["digest"](wire)]
        vals[b]=None if r is None else int(gate and r==5)
    scores[u,a]=dict(archived=int(v["joint"]),**vals)
arms=("frozen","gate","selectivity")
modes=("archived","query","purpose")
common=[u for u in ctx["roster"] if all(scores.get((u,a),{}).get(b) is not None for a in arms for b in modes)]
assert len(ctx["roster"])==31
stats={a:{b:sum(scores[u,a][b] for u in common) for b in modes} for a in arms}
changes={a:dict(Counter((str(scores[u,a]["query"])+str(scores[u,a]["purpose"])) for u in common)) for a in arms}
print(json.dumps(dict(common=len(common),assigned=31,profiles=len({ctx["cases"][u]["analysis_group_id"] for u in common}),
                      joint_passes=stats,query_to_purpose=changes),indent=2))
