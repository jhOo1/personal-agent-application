"""Fixed first-draw development replay of agreement on visible source identity."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys

from support_recovery import recover_support

HERE = Path(__file__).resolve().parent
ORIGINAL_ARGS = sys.argv[1:]
sys.argv = [str(HERE/"complete_cold.py"),"--bypass"]
with redirect_stdout(StringIO()):
    cold = run_path(sys.argv[0])
replay = cold["replay"]
read = replay["read"]
eligible = {id(row):uid for uid,row in zip(cold["eligible"],replay["public_rows"],strict=True)}
samples = []
for row,fixed in cold["audit"]:
    uid = eligible[id(row)]
    ranks = replay["rows"][uid]["aggregation"]
    orders = {r["memory_id"]:r["ipe_order"] for r in ranks}
    record = replay["BASE"].parents[1] / replay["cache"][uid]["draws"]["1"]["Writer"]
    wire = read(record.with_name("request.json"))
    assert replay["sha"](wire)==read(record)["request_sha256"]
    try:
        packet = json.loads(wire["messages"][1]["content"])
    except json.JSONDecodeError:
        packet = {}
    grounded = set(packet.get("uses",{}).get("grounding",[])) & {
        h["memory_id"] for h in packet.get("history",[])}
    assert grounded <= orders.keys()
    order_values = list(orders.values())
    rotations = [dict(zip(orders,order_values[k:] + order_values[:k])) for k in range(len(orders))]
    closed = all(v[0]!="C" for v in order_values)
    probability = sum(recover_support(v,grounded) for v in rotations)/len(rotations)
    samples.append((row, fixed, closed, {
        "fixed":0,"grounded":1,"aligned":int(recover_support(orders,grounded)),
        "presence":int(closed and bool(grounded) and any(v[0]=="B" for v in order_values)),
        "cyclic_expected":probability}))
out = {}
for mode in samples[0][3]:
    values = [0,0]
    exact = []
    switches = Counter()
    changes = [Counter(),Counter()]
    for row,fixed,_,routes in samples:
        p = routes[mode]
        switches[row["stratum"]] += p
        scores = row["scores"]["grounded"]
        for i in (0,1):
            delta = scores[i]-fixed[i]
            values[i] += fixed[i]+p*delta
            if p:
                changes[i][str((delta>0)-(delta<0))] += p
        full = [row["positions"]]*2
        exact.append((row,(1-p)*(fixed==full)+p*(scores==full)))
    joint = sum(a*b for x,a in exact if x["stratum"]=="all_A" for y,b in exact
                if y["stratum"]!="all_A" and x["family"]==y["family"] and x["input_group"]!=y["input_group"])
    out[mode] = {"match":values,"joint":joint,"switches":switches,"switched_outcomes":changes}
if "--show-cases" in ORIGINAL_ARGS:
    for row, fixed, _, routes in samples:
        if routes["aligned"]:
            uid = eligible[id(row)]
            print(uid, row["stratum"], fixed, row["scores"]["grounded"], replay["cards"][uid]["task"]["query"], file=sys.stderr)
print(json.dumps({"common":len(samples),"closed":sum(s[2] for s in samples),"results":out},indent=2))
