"""Decode the fourteen model assessments after all votes have been returned."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import re
import json
import sys

here=Path(__file__).resolve().parent
private=Path(sys.argv[1])/"runs"/here.parent.name/here.name/"private"
def indexed(filename):
    rows=[json.loads(s) for s in (private/filename).read_text().splitlines() if s.strip()]
    index={r["item"]:r for r in rows}
    assert len(rows)==len(index)==14 and set(index)==set(range(1,15))
    return index
key=indexed("review_key.jsonl")
votes=indexed("independent_review.jsonl")
out=defaultdict(Counter)
units=json.loads((private/"Writer_MANIFEST.json").read_bytes())["units"]
pairs=defaultdict(dict)
for entry in units:
    unit=entry["unit"]
    packet=json.loads(entry["request"]["messages"][1]["content"])
    pairs[unit["root_id"]][unit["method"]]={m["memory_id"] for m in packet["history"]}
cards=json.loads((private.parents[1]/"unified_development_panel_v1/private/FROZEN.json").read_bytes())["cards"]
roster=sorted(pairs,key=lambda u:sha256(("review-order-v1"+u).encode()).hexdigest())
for i,row in votes.items():
    u=roster[i-1]
    mid,=pairs[u]["RESTORE"]-pairs[u]["NARROW"]
    c=cards[u]
    labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    label=next(l for s,l in zip(c["sources"],labels,strict=True) if s["memory_id"]==mid)
    assert isinstance(row["reason"],str) and row["reason"].strip()
    for measure in ("focal","overall"):
        vote=row[measure]
        assert vote in {"X","Y","TIE"}
        outcome="tie" if vote=="TIE" else "restore" if vote==key[i]["restored"] else "narrow"
        out[measure][outcome]+=1
        out[measure+"_source_"+label][outcome]+=1
print(json.dumps(out,indent=2))
