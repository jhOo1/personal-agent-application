"""Distinguish delivery failures and decision failures without imputing a score."""
import argparse
from collections import Counter
import json
from pathlib import Path

from confirmation_results import (TRACKS, LOCK, extension, require, passed)


def diagnose(row):
    if None not in row["ratings"]:
        return "complete"
    # Only use the upper extreme to check whether a complete valid response
    # could have changed the outcome. A failing graded repetition is binding.
    t = row["track"]
    best = 3 if t == TRACKS[2] else 1
    optimistic = [s if s is not None else best for s in row["ratings"]]
    return "unresolved" if passed(t, optimistic) else "failed_graded_repeat"


def reason(text, task, stage):
    try:
        raw = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return "structure"
    if not isinstance(raw, list) or not all(isinstance(x, dict) for x in raw):
        return "structure"
    if stage == "Plan" and not 1 <= len(raw) <= 6:
        return "length"
    if stage in ("Plan", "Aspects"):
        key = "anchor" if stage == "Plan" else "owner"
        for item in raw:
            value = item.get(key, "")
            if not isinstance(value, str) or not value.strip():
                return "field"
            if key == "owner" and value == "$user":
                continue
            if value not in task["query"]:
                if value.casefold() in task["query"].casefold():
                    return f"{key}_case"
                return f"{key}_absent"
    return "schema"


def trace(root, out, rows):
    import confirmation as original
    require(original.LOCK == LOCK, "Unexpected compiler")
    cards, reserve, *_ = original.jobs(root.resolve())
    require([r["i"] for r in rows] == reserve, "Wrong panel")
    client = original.local_client(out)

    class Observer:
        def ask(self, address, stage, req):
            self.stage = stage
            self.text = client.ask(address, stage, req)
            return self.text

    failures = []
    for r in rows:
        i = r["i"]
        task, sources = cards[i]["task"], cards[i]["sources"]
        for k, status in enumerate(r["outcomes"]):
            if status == "invalid_input":
                tracer = Observer()
                try:
                    original.compile_checked(tracer, f"{original.OUTPUT}/{i:03d}-{k}", task, sources)
                except ValueError:
                    failures.append(dict(i=i, slot=k, stage=tracer.stage,
                                         category=reason(tracer.text, task, tracer.stage)))
                else:
                    raise ValueError("Did not reproduce an input failure")
            elif status == "invalid_grade":
                failures.append(dict(i=i, slot=k, stage="PersistJudge", category="invalid_grade"))
    return failures


def summarize(rows, failures):
    historical = extension()
    result = {t: Counter() for t in TRACKS}
    for row in rows:
        t = historical[row["i"]]["track"]
        stats = result[t]
        stats["assigned"] += 1
        if passed(t, row["ratings"]):
            stats["passed"] += 1
        elif diagnose(dict(row, track=t)) == "unresolved":
            stats["failed_due_to_missing"] += 1
        else:
            stats["failed_by_grade"] += 1
        stats["incomplete"] += None in row["ratings"]
        stats["upper_bound"] = stats["passed"] + stats["failed_due_to_missing"]
    failures_by_stage = {}
    for stage in sorted({f["stage"] for f in failures}):
        part = [f for f in failures if f["stage"] == stage]
        failures_by_stage[stage] = dict(draws=len(part), tasks=len({f["i"] for f in part}),
                                        categories=dict(Counter(f["category"] for f in part)))
    require(len(failures) == sum(row["ratings"].count(None) for row in rows), "Trace gap")
    return dict(by_track=result, by_stage=failures_by_stage, failures=failures)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    rows = json.loads(args.ledger.read_bytes())["rows"]
    report = summarize(rows, trace(args.root, args.out, rows))
    print(report["by_track"], report["by_stage"])
    if args.save:
        args.save.write_text(json.dumps(report, indent=1) + "\n", encoding="utf8", newline="\n")
