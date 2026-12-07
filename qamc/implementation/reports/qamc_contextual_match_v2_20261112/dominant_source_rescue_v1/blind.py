"""Produce a private masked behavioral review form from completed writer receipts."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

here=Path(__file__).resolve().parent
root=Path(sys.argv[1])/"runs"/here.parent.name
study=root/here.name
def read(path):
    return json.loads(path.read_bytes())
def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()
cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
pairs=defaultdict(dict)
for p in (study/"Writer/visible").glob("*/record.json"):
    r=read(p)
    assert r["status"]=="OK"
    u,arm=r["unit"]["root_id"],r["unit"]["method"]
    packet=json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
    pairs[u][arm]=({s["memory_id"] for s in packet["history"]},read(p.with_name("response.json"))["answer"])
roster=sorted(pairs,key=lambda u:digest("review-order-v1"+u))
assert len(roster)==14
flips=set(sorted(roster,key=lambda u:digest("review-position-v1"+u))[:7])
rows,key=[],[]
for i,u in enumerate(roster,1):
    a,b=pairs[u]["NARROW"],pairs[u]["RESTORE"]
    mid,=b[0]-a[0]
    c=cards[u]
    texts={s["memory_id"]:s["text"] for s in c["sources"]}
    rows.append(dict(item=i,task=c["task"],focal_source=texts[mid],
                     other_sources=[s["text"] for s in c["sources"] if s["memory_id"]!=mid],
                     X=b[1] if u in flips else a[1],Y=a[1] if u in flips else b[1]))
    key.append(dict(item=i,restored="X" if u in flips else "Y"))
for filename,values in (("masked.jsonl",rows),("review_key.jsonl",key)):
    path=study/"private"/filename
    text="".join(json.dumps(v,ensure_ascii=False)+"\n" for v in values)
    if path.exists():
        assert path.read_text()==text
    else:
        path.write_text(text)
