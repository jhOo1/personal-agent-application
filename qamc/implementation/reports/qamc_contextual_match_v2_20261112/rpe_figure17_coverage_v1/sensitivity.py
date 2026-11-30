"""Measure activation and reused-answer concentration without additional inference."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from summarize import ARMS, TRACKS, aggregate, match


def review(rows):
    live = [r for r in rows if all(r["methods"][a]["answer_sha256"] for a in ARMS)]
    ordered = sorted(live, key=lambda r:sha256(("wave1-exact-sensitivity:"+r["uid"]).encode()).digest())
    unique = {}
    for r in ordered:
        pair = (r["group"],*(r["methods"][a]["answer_sha256"] for a in ARMS))
        unique.setdefault(pair,r)
    strata = {"open":[r for r in rows if r["history_open"]],
              "closed":[r for r in rows if not r["history_open"]],
              "unique_group_and_answer_pair":list(unique.values())}
    grouped = {}
    for track in TRACKS:
        delta = Counter()
        for r in rows:
            x,y = (match(r,a,track) for a in ARMS)
            if x is not None and y is not None:
                delta[r["group"]] += y-x
        grouped[track] = dict(deltas=delta,positive=sum(x>0 for x in delta.values()),
                              negative=sum(x<0 for x in delta.values()),tied=sum(x==0 for x in delta.values()))
    return dict(paired={t:{key:aggregate(seq,t) for key,seq in strata.items()} for t in TRACKS},
                source_groups=grouped,method="One representative per source group and exact answer pair by UID hash.")


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("wave",type=Path)
    args = cli.parse_args()
    print(json.dumps(review(json.loads(args.wave.read_bytes())["rows"]),sort_keys=True,indent=2))
