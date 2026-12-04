"""Compute full-roster bounds from own-history grades and existing cross-grades."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def rows(name):
    return json.loads((HERE / name).read_text())


def verdict(grades, n):
    if any(x is not None and x != n for x in grades):
        return "fail"
    return "unknown" if None in grades else "pass"


def analyze():
    grades = rows("QWEN_WRITER_CORRECTION.json")["rows"]
    def key(r):
        return r["task"], r["ignore"], r["applicable"]
    enrolled = rows("ALL_PAIR_FIXED_CONTROLS.json")["pairs"]
    exchanges = {key(r): r for r in rows("GAIN_TRANSFER_RESULTS.json")["rows"]}
    expected = {(a["task"], a["task_history"], b["task_history"])
                for a in grades if a["stratum"] == "all_A" for b in grades
                if b["stratum"] == "contains_C" and b["task"] == a["task"]}
    assert expected == {key(r) for r in enrolled} and len(expected) == len(enrolled) == 86
    by_history = {(r["task"], r["task_history"]): r for r in grades}
    counts = Counter()
    controls = Counter()
    unresolved = Counter()
    union = Counter()
    for row in enrolled:
        k = key(row)
        b = by_history[k[0], k[2]]
        own = verdict(b["scores"]["KEEP"], b["positions"])
        fixed = "pass" in (row["FIGURE17_EMPTY"], row["CLOSED_E"])
        controls["witness" if fixed else "missing" if "unknown" in
                 (row["FIGURE17_EMPTY"], row["CLOSED_E"]) else "both_fail"] += 1
        if k in exchanges:
            assert own == "pass"
            transfer = exchanges[k]["transferred"]
        elif own == "fail":
            transfer = "fail"
        else:
            transfer = "unknown"
            unresolved[own] += 1
        counts[transfer] += 1
        union["witness" if fixed or transfer == "pass" else "unestablished"] += 1
    return dict(pairs=len(enrolled), applicable_KEEP_shared=counts, unresolved_own_grade=unresolved,
                task_only_controls=controls, any_observed_witness=union)


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
