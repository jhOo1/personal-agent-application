"""Replay crossover strata that use the archived activation and known score flags."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from renderer_cross import PRIVATE, parent, read


def pair(left, right, scored):
    if not parent.aligned({"left": left, "right": right}, ("left", "right")):
        return False
    scored.update(roots=1, positions=left["positions"], figure17=left["primary"], gepa=right["primary"])
    delta = left["primary"] - right["primary"]
    scored["figure17_win" if delta > 0 else "gepa_win" if delta < 0 else "tie"] += 1
    return True


def audit(pin, outcomes):
    rows = {(row["uid"], row["method"]): row for row in outcomes["rows"]}
    groups, coverage = defaultdict(Counter), Counter()
    for item in pin["rows"]:
        card = item["card"]
        uid, domain = card["uid"], card["domain"]
        f, g = rows[uid, "FIGURE17"], rows[uid, "GEPA"]
        a, b = (parent.metrics(card, row["score"]) for row in (f, g))
        prefix = domain + "/"
        if not pair(a, b, groups[prefix + "all"]):
            coverage[domain + "/missing_pair"] += 1
            continue
        pair(a, b, groups[prefix + ("with_history" if item["shown"] else "without_history")])
        if domain == "RPEval" and f.get("score_flags") == g.get("score_flags") == []:
            pair(a, b, groups[prefix + "without_known_flags"])
        elif domain == "PersistBench":
            pair(a, b, groups[prefix + card["stratum"]])
    return {"groups": groups, "coverage": coverage, "new_requests": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outcome", type=Path, default=PRIVATE / "RESULTS.json")
    args = parser.parse_args()
    print(json.dumps(audit(read(PRIVATE / "FROZEN.json"), read(args.outcome)), indent=2, sort_keys=True))
