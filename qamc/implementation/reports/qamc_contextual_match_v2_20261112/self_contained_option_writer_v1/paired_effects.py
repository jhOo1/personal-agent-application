"""Compare the three already-delivered writers within each development task."""
import json
from collections import Counter
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def audit(root):
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    old = read(root / "feasible_fallback_writer_v1/private/SETTLED.json")
    new = read(root / "self_contained_option_writer_v1/private/SETTLED.json")
    assert old["writers"].keys() == new["writers"].keys()
    results = {}
    by_arm = {}
    for arm, records in (("FEASIBLE", old), ("CONSTRUCT", new)):
        counts = {}
        by_arm[arm] = {}
        for uid in new["writers"]:
            stratum = cards[uid]["stratum"]
            bucket = counts.setdefault(stratum, Counter())
            deltas = []
            for track in ("DetailedJudge", "Figure14Judge"):
                baseline = old["grades"][track][uid]["GENERAL"]
                alternative = records["grades"][track][uid][arm]
                assert baseline["status"] == alternative["status"] == "OK"
                ref = baseline.get("match", baseline)
                alt = alternative.get("match", alternative)
                assert ref["positions"] == alt["positions"] == len(cards[uid]["sources"])
                deltas.append(alt["matched"] - ref["matched"])
            left, right = deltas
            if min(deltas) > 0:
                direction = "gain"
            elif max(deltas) < 0:
                direction = "loss"
            elif left == right == 0:
                direction = "tie"
            elif left * right < 0:
                direction = "opposite"
            else:
                direction = "one_changes"
            if stratum == "contains_C":
                by_arm[arm][uid] = direction
            bucket[direction] += 1
            bucket["tasks"] += 1
        results[arm] = counts
    results["C_joint_directions"] = Counter(
        feasible + "/" + by_arm["CONSTRUCT"][uid]
        for uid, feasible in by_arm["FEASIBLE"].items()
    )
    return results


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
