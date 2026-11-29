"""Summarize observed selection, final choice and correctness changes on aligned cases."""
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("query_reader", "option_reader", "difference_reader")


def summarize(rows):
    scores = {}
    for arm in ARMS:
        counts = Counter()
        sizes = Counter()
        for row in rows:
            outcome = row["options"][arm]
            if outcome["ids"] is not None:
                sizes[len(outcome["ids"])] += 1
            if outcome["correct"] is None:
                counts["missing"] += 1
                continue
            counts["correct"] += int(outcome["correct"])
            counts["valid"] += 1
            if not row["duplicate"] and not row["repeated_question"]:
                counts["clean_correct"] += int(outcome["correct"])
                counts["clean_valid"] += 1
        scores[arm] = {"native": counts, "number_of_selected_records": sizes}
    changes = {}
    for left, right in combinations(ARMS, 2):
        counts = Counter()
        changed = []
        for row in rows:
            a, b = (row["options"][arm] for arm in (left, right))
            if any(x["ids"] is None for x in (a, b)):
                counts["missing_selection"] += 1
                continue
            counts["comparable_selections"] += 1
            counts["different_selection"] += int(a["ids"] != b["ids"])
            if any(x["letter"] is None for x in (a, b)):
                counts["missing_choice"] += 1
                continue
            counts["comparable_choices"] += 1
            counts["different_choice"] += int(a["letter"] != b["letter"])
            if a["correct"] != b["correct"]:
                changed.append(row["uid"])
        changes[f"{left}/{right}"] = {"counts": counts, "correctness_changes": changed}
    return {"scores": scores, "changes": changes}


if __name__ == "__main__":
    data = json.loads((HERE / "SEMANTIC_RESULTS.json").read_text())
    print(json.dumps(summarize(data["rows"]), indent=2, sort_keys=True))
