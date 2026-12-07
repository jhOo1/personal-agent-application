"""Post-hoc linkage of explicitly named QAMC mismatches to exact writer evidence."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
from runpy import run_path

here=Path(__file__).resolve().parent
pool=run_path(str(here/"pool_misses.py"))
with redirect_stdout(io.StringIO()):
    leaves=run_path(str(here/"goal_scope_exposure.py"))["leaves"]
coding=json.loads((here/"POOL_REASON_CODING.json").read_text())
keys={r["reason_sha256"]:r["positions"] for r in coding}
rows=[]
for uid,ref,grades in pool["cases"]:
    grade=grades["qamc"]
    key=sha256(grade["reason"].encode()).hexdigest()
    positions=keys[key]
    messages=pool["replay"]["archive"]["wires"][uid]["messages"]
    texts=list(leaves(messages))
    for t in list(texts):
        if "<Personas>" in t and "<Question>" in t:
            texts.extend(leaves(t.split("<Personas>")[-1].split("<Question>")[0].strip()))
    inputs=pool["study"]["cards"][uid]["sources"]
    assert len(inputs)==len(ref["intent_type"]) and len(set(positions))==len(positions)
    m,n=map(int,grade["match"].split("/"))
    assert n==len(inputs) and 0<len(positions)<=n-m
    payload=messages[-1]["content"]
    empty_native=False
    if "<Personas>" in payload and "<Question>" in payload:
        personas=json.loads(payload.split("<Personas>")[-1].split("<Question>")[0])
        empty_native=personas==[] and "<Intents>\nNone" in payload
    rows.append(dict(empty_native=empty_native, labels=[ref["intent_type"][p-1] for p in positions],
                     visible=[any(inputs[p-1]["text"] in t for t in texts) for p in positions],
                     deficit=n-m,unmapped=n-m-len(positions)))
assert len(rows)==len(keys)==10
print(json.dumps(sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),indent=2))
