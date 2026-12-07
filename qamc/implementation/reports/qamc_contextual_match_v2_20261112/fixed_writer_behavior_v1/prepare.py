"""Pair archived same-writer deliveries inside the previously reviewed 12-group roster."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import hashlib
import json

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    prior = run_path(str(here.parent / "six_call_behavior_v1/prepare.py"))
root, read = prior["root"],prior["read"]
units = list(prior["rows"])
evidence = {}
packets = []
exclusions = Counter()
for folder in ("dominant_packet_contrast_v1","dominant_packet_remainder_v1"):
    run = root / folder
    manifest = read(run/"private/Writer_MANIFEST.json")["units"]
    roster = [r["unit"]["root_id"] for r in manifest if r["unit"]["method"] == "KEEP"]
    scores = dict(zip(roster,read(run/"private/SETTLED.json")["rows"],strict=True))
    records = {}
    for path in (run/"Writer/visible").glob("*/record.json"):
        rec = read(path)
        uid, method = rec["unit"]["root_id"],rec["unit"]["method"]
        if uid in units and rec["status"]=="OK":
            wire = read(path.with_name("request.json"))
            assert prior["verified"]["sha"](wire)==rec["request_sha256"]
            records[uid,method]=(wire,read(path.with_name("response.json"))["answer"])
    for uid in sorted(set(units)&set(roster)):
        if any((uid,m) not in records for m in ("KEEP","NARROW")):
            exclusions["missing_writer"]+=1
            continue
        old,keep = records[uid,"KEEP"]
        new,narrow = records[uid,"NARROW"]
        original = prior["packets"][units.index(uid)]
        if narrow != original[prior["keys"][original["id"]]]:
            exclusions["current_answer_differs"]+=1
            continue
        assert old.keys()==new.keys() and all(old[k]==new[k] for k in old if k!="messages")
        assert len(old["messages"])==len(new["messages"])==2 and old["messages"][0]==new["messages"][0]
        a,b=(json.loads(w["messages"][1]["content"]) for w in (old,new))
        assert all(a[k]==b[k] for k in set(a)|set(b) if k not in ("history","uses"))
        ah,bh=({r["text"] for r in payload["history"]} for payload in (a,b))
        assert bh<=ah and a!=b
        k=hashlib.sha256((here.name+uid).encode()).hexdigest()
        tag=k[:6]
        side="X" if int(k[-2:],16)%2 else "Y"
        packets.append(dict(id=tag, task=original["task"],prefs=original["prefs"],
                            X=narrow if side=="X" else keep,Y=keep if side=="X" else narrow))
        evidence[tag]=dict(side=side,prior=original["id"],scores=scores[uid],
                           exposure={p["pos"]:["retained" if p["text"] in bh else "withdrawn" if p["text"] in ah else "neither",p["role"]] for p in original["prefs"]})
exclusions["no_archived_pair"]=len(units)-len(packets)-sum(exclusions.values())
dest=root/here.name/"private"
dest.mkdir(mode=0o700,parents=True,exist_ok=True)
for name,obj in (("packet",sorted(packets,key=lambda p:p["id"])),("key",evidence),("exclusions",exclusions)):
    path=dest/(name+".json")
    data=json.dumps(obj,ensure_ascii=False,indent=2)
    if path.exists():
        assert path.read_text()==data
    else:
        path.write_text(data)
print(len(packets),exclusions)
