"""Bound unchanged-answer success for KEEP vs same-writer EMPTY on the full roster."""
from collections import Counter, defaultdict
import json

from all_pair_transfer import analyze, rows, verdict


def compare(pair_outcomes=None):
    keep = {}
    analyze(keep)
    grades = {(r["task"], r["task_history"]): r for r in rows("QWEN_WRITER_CORRECTION.json")["rows"]}
    initial = {(r["task"], r["ignore"], r["applicable"]) for r in rows("GAIN_TRANSFER_RESULTS.json")["rows"]}
    partitions = defaultdict(Counter)
    crossed = rows("EMPTY_TRANSFER_COMPLETION.json")
    target = tuple(crossed["pair"][k] for k in ("task", "ignore", "applicable"))
    assert target in keep
    for key, kept in keep.items():
        task, _, applicable = key
        row = grades[task, applicable]
        own = verdict(row["scores"]["EMPTY"], row["positions"])
        if not row["intervened"]:
            # Both assignments reuse the very same original terminal delivery.
            assert row["scores"]["KEEP"] == row["scores"]["EMPTY"] == row["scores"]["old"]
            empty = kept
        else:
            # An own-history failure rules out passing both histories. A pass
            # alone supplies no verdict on the ignore-history partner.
            empty = "fail" if own == "fail" else "unknown"
        if key == target:
            assert row["intervened"] and own == "pass" and empty == "unknown"
            empty = verdict(crossed["grades"].values(), crossed["positions"])
        if pair_outcomes is not None:
            pair_outcomes[key] = (kept, empty)
        for label in ("all", "initial_gain" if key in initial else "remaining"):
            partitions[label][kept, empty] += 1
    report = {}
    for label, cells in partitions.items():
        lower = sum(n * (int(k == "pass") - int(e != "fail")) for (k, e), n in cells.items())
        upper = sum(n * (int(k != "fail") - int(e == "pass")) for (k, e), n in cells.items())
        report[label] = {"pairs": sum(cells.values()), "net_pair_bounds": [lower, upper],
                         "keep_empty": {k + "/" + e: n for (k, e), n in sorted(cells.items())}}
    return report


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True))
