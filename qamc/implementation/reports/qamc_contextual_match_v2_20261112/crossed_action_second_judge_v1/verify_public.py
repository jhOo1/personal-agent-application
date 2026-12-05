"""Recompute the crossed outcome and missing-data bounds from anonymous patterns."""
from collections import Counter
from itertools import product
import json
from pathlib import Path


def verify(data):
    patterns = data["pattern_counts"]
    target = [1,1,1,1,0,1]
    assert sum(patterns.values()) == data["verified"] == 15
    assert data["new_calls"] == 6*data["verified"]
    vals = {"pass":[1],"fail":[0],"uncertain":[0,1],"missing":[0,1]}
    metrics, overlap, cross = {}, [0,0], Counter()
    for joint,n in patterns.items():
        sides = [s.split("/") for s in joint.split(" | ")]
        assert all(len(s)==6 for s in sides)
        for a,b in zip(*sides):
            cross[a+"/"+b]+=n
        flags = []
        for k,side in zip(("astra","qwen"),sides):
            ds = list(product(*(vals[x] for x in side)))
            events = [list(x)==target for x in ds]
            flags.append((all(events),any(events)))
            for name,counts in (("primary",events),("restrictive_loss",[x[2]-x[4] for x in ds]),
                                ("other_loss",[x[3]-x[5] for x in ds]),("interaction",[x[2]-x[4]-x[3]+x[5] for x in ds])):
                sums = metrics.setdefault(k,{}).setdefault(name,[0,0])
                sums[0] += n*min(counts)
                sums[1] += n*max(counts)
        for i in (0,1):
            overlap[i] += n*all(v[i] for v in flags)
    assert metrics == data["comparisons"] and overlap == data["same_family_primary"]
    assert dict(data["astra_then_qwen"]) == cross


if __name__ == "__main__":
    verify(json.loads(Path(__file__).with_name("RESULTS.json").read_bytes()))
    print("Verified six-cell patterns, selection-conditioned bounds and paired assessor agreement.")
