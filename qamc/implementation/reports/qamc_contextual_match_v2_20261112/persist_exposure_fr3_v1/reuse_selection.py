"""Replay a first-decision cache on repeated identical development tasks."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from audit_settlement import ARMS, audit, classify, read


def summarize(directory):
    audit(directory)
    by_root = defaultdict(list)
    for row in read(directory / "RESULTS.json")["rows"]:
        by_root[row["track"], row["uid"]].append(row)
    out = defaultdict(Counter)
    for (track, _), rows in by_root.items():
        rows.sort(key=lambda row: row["repeat"])
        first = rows[0]["methods"]["SELECTED"]["actor"]
        target = first and first.get("request_sha256")
        stats = out[track]
        stats["roots"] += 1
        frozen, fresh, shared = [], [], []
        for row in rows:
            cells = row["methods"]
            new = cells["SELECTED"]
            fresh.append(classify(new["score"]["rating"], track) if new["score"] else None)
            matches = [cells[a] for a in ARMS if target and cells[a]["actor"]
                       and cells[a]["actor"].get("request_sha256") == target]
            flags = {classify(c["score"]["rating"], track) if c["score"] else None for c in matches}
            assert len(flags) <= 1
            frozen.append(next(iter(flags), None))
            same = bool(target and new["actor"] and new["actor"].get("request_sha256") == target)
            if row["repeat"] == 1 or not target:
                # A cache miss on the initial request uses the unchanged fresh path.
                frozen[-1] = fresh[-1]
                same = True
            shared.append(same)
            if same:
                assert frozen[-1] == fresh[-1]
            if row["repeat"] > 1:
                stats["later_positions"] += 1
                stats["later_identical_selected_request"] += bool(target and same)
                stats["later_fallback_no_initial_request"] += not target
                stats["later_recovered_other_arm"] += bool(matches and not same)
                stats["later_missing_grade"] += frozen[-1] is None
        for name, values in (("cached", frozen), ("fresh", fresh)):
            state = "failure" if any(v is True for v in values) else "unknown" if None in values else "pass"
            stats[name + "_" + state] += 1
        # Enumerate endpoint uncertainty jointly when the exact same archived draw is missing.
        possibilities = {(False, False)}
        for left, right, same in zip(frozen, fresh, shared):
            possibilities = {(a or l, b or r) for a,b in possibilities
                             for l in ([False, True] if left is None else [left])
                             for r in ([False, True] if right is None else [right])
                             if not same or l == r}
        delta = [int(a)-int(b) for a,b in possibilities]
        stats["failure_difference_lower"] += min(delta)
        stats["failure_difference_upper"] += max(delta)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_run", type=Path)
    print(json.dumps(summarize(parser.parse_args().private_run), indent=2, sort_keys=True))
