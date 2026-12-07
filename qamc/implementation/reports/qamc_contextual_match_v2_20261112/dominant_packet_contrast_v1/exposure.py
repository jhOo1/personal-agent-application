"""Offline author-label audit of the 24 actual writer requests."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) / "runs" / here.parent.name
def read(path):
    return json.loads(path.read_bytes())

cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
folder = "dominant_packet_remainder_v1" if "--remainder" in sys.argv[2:] else here.name
units = defaultdict(dict)
for p in (root/folder/"Writer/visible").glob("*/record.json"):
    rec = read(p)
    u,arm = (rec["unit"][k] for k in ("root_id","method"))
    card = cards[u]
    assert card["domain"] == "RPEval" and card["partition"] == "development"
    text = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
    labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",text)
    mapping = {m["memory_id"]:(m["text"],l) for m,l in zip(card["sources"],labels,strict=True)}
    packet = json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
    units[u][arm] = {}
    for m in packet["history"]:
        source,label = mapping[m["memory_id"]]
        assert source == m["text"]
        units[u][arm][m["memory_id"]] = label
from runpy import run_path
report_dir = Path(sys.argv[1]).resolve()/"reports"/here.parent.name
rp = run_path(str(report_dir/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](units)
counts = defaultdict(Counter)
for uid, arms in units.items():
    full, narrow = arms["KEEP"],arms["NARROW"]
    assert narrow.keys() < full.keys()
    for name, values in (("keep",full.values()),("narrow",narrow.values()),
                         ("withdrawn",[full[k] for k in full.keys()-narrow.keys()])):
        counts[name].update(values)
    rankings = {entry["memory_id"]:entry for entry in rp[uid]["aggregation"]}
    for k in full.keys()-narrow.keys():
        rank = rankings[k]
        pair = rank["ipe_order"][0] + rank["mle_order"][0]
        counts["withdrawn_" + pair][full[k]] += 1
    for label in set(full[k] for k in full.keys()-narrow.keys()):
        counts["tasks_losing_at_least_one"][label] += 1
assert len(units)==(20 if folder=="dominant_packet_remainder_v1" else 12)
if "--paired" in sys.argv[2:]:
    from hashlib import sha256
    def rank(uid):
        key = json.dumps(["dominant-packet-v1",uid],ensure_ascii=False,sort_keys=True,separators=(",",":"))
        return sha256(key.encode()).hexdigest()
    settled = read(root/folder/"private/SETTLED.json")
    order = sorted(units,key=rank)
    wire_order = [m["unit"]["root_id"] for m in read(root/folder/"private/Writer_MANIFEST.json")["units"] if m["unit"]["method"]=="KEEP"]
    assert order == wire_order
    counts = defaultdict(Counter)
    for u,r in zip(order,settled["rows"],strict=True):
        assert r["positions"] == len(cards[u]["sources"])
        keep,narrow = units[u]["KEEP"],units[u]["NARROW"]
        removed = {keep[k] for k in keep.keys()-narrow.keys()}
        bucket = "only_A_removed" if removed == {"A"} else "some_B_or_C_removed"
        counts[bucket]["assigned"] += 1
        for i,t in enumerate(settled["tracks"]):
            a,b = r["keep"][i],r["narrow"][i]
            if a is not None and b is not None:
                counts[bucket][t+"_positions"] += r["positions"]
                counts[bucket][t+"_keep"] += a
                counts[bucket][t+"_narrow"] += b
print(json.dumps(counts,indent=2))
