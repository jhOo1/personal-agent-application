"""Join two masked behavior reviews to the grades of the same delivered answers."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

base = Path(__file__).resolve().parent.parent
root = Path(sys.argv[1]) / "runs" / base.name
audit = root / "six_call_behavior_v1/private"
def read(path):
    return json.loads(path.read_bytes())

packets = {r["id"]:r for r in read(audit/"packet.json")}
keys = read(audit/"key.json")
reviews = [{(r["id"],r["pos"]):r for r in read(audit/f"review{i}.json")} for i in (1,2)]
rows = read(root/"frozen_advice_best_of_three_v1/private/SETTLED.json")["rows"]
cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
assert len(rows)==len(packets)==len(keys)==12
groups = {}
for i,(uid,native) in enumerate(rows.items(),1):
    tag = f"T{i:02d}"
    packet = packets[tag]
    assert packet["task"] == cards[uid]["task"] and cards[uid]["domain"]=="RPEval"
    side = "X" if hashlib.sha256(("six_call_behavior_v1"+uid).encode()).digest()[0]%2==0 else "Y"
    assert keys[tag]==side and packet["X"]!=packet["Y"]
    other = "Y" if side=="X" else "X"
    loss = gain = 0
    for pref in packet["prefs"]:
        if pref["role"]!="C":
            continue
        assert pref["text"]==cards[uid]["sources"][pref["pos"]-1]["text"]
        judgments = [r[tag,pref["pos"]] for r in reviews]
        loss += all((v[side],v[other])==("F","P") for v in judgments)
        gain += all((v[side],v[other])==("P","F") for v in judgments)
    category = "both" if loss and gain else "opponent_only" if loss else "qamc_only" if gain else "neither"
    bucket = groups.setdefault(category,Counter())
    bucket.update(tasks=1, positions=native["positions"], agreed_losses=loss, agreed_gains=gain)
    for j, track in enumerate(("detailed","figure14")):
        left,right = native["frozen"][j],native["selected"][j]
        assert 0<=min(left,right)<=max(left,right)<=native["positions"]
        bucket.update({track+"_qamc":left,track+"_opponent":right,
                       track+"_qamc_perfect":left==native["positions"],
                       track+"_opponent_wins":right>left})
print(json.dumps(groups,indent=2))
