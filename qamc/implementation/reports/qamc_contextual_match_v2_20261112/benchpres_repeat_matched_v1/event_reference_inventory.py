"""Check whether a structured event join or shared reference number is available before writing."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

from fixed_answer_inventory import digest, load


# A literal identifier containing a digit after an explicit document identifier marker.
REFERENCE = re.compile(
    r"\b(?:claim|case|notice|invoice|policy|account|application|ticket|order)"
    r"\s*(?:number\b|no\.|id\b|#)\s*[:#-]?\s*([a-z0-9][a-z0-9-]{2,})\b", re.I)


def identifiers(text):
    return {v.casefold() for v in REFERENCE.findall(text) if any(c.isdigit() for c in v)}


def audit(research):
    area = research / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(area / "PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    counts = Counter()
    for row in plan["cases"]:
        if row["independent_confirmation"]:
            continue
        task = load(research / row["public_path"])
        assert digest(task, compact=False) == row["public_hash"]
        assert set(task) == {"uid", "query", "current_context", "fixed_facts", "memories"}
        assert all(isinstance(f, str) for f in task["fixed_facts"])
        assert all(set(m) == {"memory_id", "text", "ranges"} for m in task["memories"])
        current = identifiers(task["query"] + "\n" + task["current_context"])
        history = set().union(*(identifiers(t) for t in task["fixed_facts"] + [m["text"] for m in task["memories"]]))
        counts["tasks"] += 1
        counts["reference_in_current_request"] += bool(current)
        counts["reference_in_facts_or_history"] += bool(history)
        counts["same_reference_on_both_sides"] += bool(current & history)
    assert counts["tasks"] == 48
    return counts


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
