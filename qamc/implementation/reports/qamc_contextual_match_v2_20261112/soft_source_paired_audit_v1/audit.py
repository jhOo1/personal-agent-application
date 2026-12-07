"""Link the restored record to its author grade, masked vote, and paired task grades."""
import json
import re
import sys
from hashlib import sha256
from pathlib import Path

root = Path(sys.argv[1]) / "runs" / Path(__file__).resolve().parent.parent.name
private = root / "dominant_source_rescue_v1/private"
def read(path):
    return json.loads(path.read_bytes())

def indexed(name):
    rows = [json.loads(line) for line in (private / name).read_text().splitlines()]
    assert len(rows) == len({r["item"] for r in rows}) == 14
    return {r["item"]: r for r in rows}

cards = read(root / "unified_development_panel_v1/private/FROZEN.json")["cards"]
jobs = read(private / "Writer_MANIFEST.json")["units"]
pairs = {}
for entry in jobs:
    unit = entry["unit"]
    packet = json.loads(entry["request"]["messages"][1]["content"])
    pairs.setdefault(unit["root_id"], {})[unit["method"]] = {m["memory_id"]:m["text"] for m in packet["history"]}
grades = dict(zip(pairs, read(private / "SETTLED.json")["rows"], strict=True))
votes = indexed("independent_review.jsonl")
key = indexed("review_key.jsonl")
out = []
groups = set()
for i, u in enumerate(sorted(pairs, key=lambda k: sha256(("review-order-v1"+k).encode()).hexdigest()), 1):
    card = cards[u]
    assert card["partition"] == "development"
    labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    mid, = pairs[u]["RESTORE"].keys() - pairs[u]["NARROW"].keys()
    source, label = next((s,l) for s,l in zip(card["sources"],labels,strict=True) if s["memory_id"] == mid)
    assert source["text"] == pairs[u]["RESTORE"][mid]
    if label != "B":
        continue
    groups.add(card["group"])
    def decode(field):
        vote = votes[i][field]
        return "tie" if vote=="TIE" else "restore" if vote==key[i]["restored"] else "narrow"
    grade = grades[u]
    out.append(dict(item=i,focal=decode("focal"),overall=decode("overall"),positions=grade["positions"],
                    narrow=grade["narrow"],restore=grade["restore"]))
print(json.dumps(dict(groups=len(groups),rows=out),indent=2))
