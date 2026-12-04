"""Decode a completed independent review after validating its packet and quoted evidence."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def score(packet, key, returned):
    data = packet.read_bytes()
    if returned["packet"] != sha256(data).hexdigest() or returned["complete"] is not True:
        raise ValueError("Incorrect packet or unfinished review")
    if any("packet_sha256" in row for row in key) and any(row.get("packet_sha256") != returned["packet"] for row in key):
        raise ValueError("Coordinator key belongs to a different packet")
    views = {str(r["item"]):r for r in map(json.loads,data.splitlines())}
    keys = {str(r["item"]):r for r in key if not r["missing"]}
    ratings = returned["ratings"]
    if views.keys()!=keys.keys() or views.keys()!=ratings.keys():
        raise ValueError("Returned assignments differ from the packet")
    counts = Counter()
    for item,view in views.items():
        rating=ratings[item]
        verdict=rating["verdict"]
        if verdict not in ("X","Y","mixed","equivalent","insufficient") or not rating["reason"].strip():
            raise ValueError("Missing verdict or rationale")
        if verdict!="insufficient" and any(not rating["quote"+s].strip() or rating["quote"+s].strip() not in view[s] for s in ("X","Y")):
            raise ValueError("Supporting quotation does not match the answer")
        counts[keys[item][verdict] if verdict in ("X","Y") else verdict] += 1
    return dict(allocated=len(key),reviewed=len(views),missing=len(key)-len(views),verdicts=dict(counts))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("packet","key","returned"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    print(json.dumps(score(a.packet,json.loads(a.key.read_bytes()),json.loads(a.returned.read_bytes())),indent=2))
