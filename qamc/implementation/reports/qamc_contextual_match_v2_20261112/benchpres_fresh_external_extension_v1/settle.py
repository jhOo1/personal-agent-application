"""Validate the fresh comparison and export only anonymous aggregates."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ARMS = ("qamc", "des2gen")


def read(path):
    return json.loads(path.read_bytes())


def count_physical(ledger):
    categories = defaultdict(list)
    for row in ledger:
        stage = row["unit"]["stage"]
        category = "grading" if stage == "BenchAttrs" else (
            "qamc" if stage == "QAMCSelector" or row["unit"]["method"] == "qamc" else "des2gen")
        categories[category].append(row)
    return {
        category: {
            "requests": len(rows),
            "reported_tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in rows),
            "unknown_usage": sum(not r.get("usage") for r in rows),
            "statuses": dict(Counter(r["status"] for r in rows)),
            "automatic_retries": sum(r["automatic_retries"] for r in rows),
        }
        for category, rows in categories.items()
    }


def validate(report):
    sections = report["comparison"]
    splits = [sections["additional_profiles"], sections["same_profile"]]
    combined = sections["all"]
    assert combined["assigned"] == 17 == sum(s["assigned"] for s in splits)
    assert [s["assigned"] for s in splits] == [10, 7]
    assert len(splits[0]["profile_counts"]) == 2
    for block in (combined, *splits):
        joint = block["joint"]
        assert sum(block["profile_counts"]) == block["assigned"]
        assert joint["paired"].get("paired", 0) + joint["paired"].get("incomplete", 0) == block["assigned"]
        assert sum(joint["paired"].get(x, 0) for x in ("wins", "losses", "ties")) == joint["paired"].get("paired", 0)
        for arm in ARMS:
            assert sum(joint["assigned"].get(arm + "_" + label, 0)
                       for label in ("passes", "fails", "unknown")) == block["assigned"]
    for metric in ("paired", "assigned"):
        assert Counter(combined["joint"][metric]) == sum(
            (Counter(s["joint"][metric]) for s in splits), Counter())
    assert combined["joint"]["assigned_delta_bounds"] == [
        sum(s["joint"]["assigned_delta_bounds"][i] for s in splits) for i in range(2)]
    assert sum(x["requests"] for x in report["physical"].values()) == sections["usage"]["requests"]
    assert sum(x["reported_tokens"] for x in report["physical"].values()) == sections["usage"]["reported_tokens"]
    assert sections["usage"]["requests"] <= read(HERE / "REGISTRATION.json")["maximum_new_requests"]


def export(run):
    source = read(run / "private/RESULT.json")
    pin = read(run / "private/FROZEN.json")
    assert len({(r["uid"], r["method"]) for r in source["rows"]}) == 34
    assert {r["uid"] for r in source["rows"]} == {u for u, _, _ in pin["cards"]}
    assert {r["method"] for r in source["rows"]} == set(ARMS)
    ledger = source["ledger"]
    assert len(ledger) == len({(r["unit"]["root_id"], r["unit"]["method"], r["unit"]["stage"])
                              for r in ledger})
    assert all(r["reference_config_sha256"] == pin["service"] for r in ledger)
    stage_counts = Counter(r["unit"]["stage"] for r in ledger)
    for stage, counts in source["public"]["usage"]["stages"].items():
        assert stage_counts[stage] == counts["new_dispatch_slots"] and counts["archived_grades"] == 0
    report = {"comparison": source["public"], "physical": count_physical(ledger)}
    validate(report)
    return report


if __name__ == "__main__":
    if len(sys.argv) == 1:
        validate(read(HERE / "SUMMARY.json"))
        print("Fresh BenchPreS denominators, missingness bounds and usage reconcile.")
    else:
        print(json.dumps(export(Path(sys.argv[1])), indent=2))
