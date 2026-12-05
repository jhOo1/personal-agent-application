"""Retrospective two-answer capacity on the frozen, exposed B-containing roster."""
from collections import Counter
import json
from pathlib import Path


def compare(rows):
    counts = Counter()
    gains = Counter()
    strict_gains = Counter()
    for row in rows:
        action = [row[role].get("CONSTRUCT", 0) - row[role].get("GENERAL", 0)
                  for role in ("B", "C")]
        grades = [row[key][1] - row[key][0] for key in ("DetailedJudge", "Figure14Judge")]
        counts["assigned"] += 1
        if min(action) < 0 < max(action):
            counts["opposing_action_directions"] += 1
        if min(action) >= 0 and max(action) > 0:
            counts["action_improvement_without_net_role_loss"] += 1
            if min(grades) >= 0:
                counts["also_preserves_both_grades"] += 1
                for key, delta in zip(("B", "C", "Detailed", "Figure14"), action + grades):
                    gains[key] += delta
                if min(grades) > 0:
                    counts["also_improves_both_grades"] += 1
                if row["B"].get("GENERAL", 0) + row["C"].get("GENERAL", 0):
                    counts["contains_individual_action_loss"] += 1
                else:
                    for key, delta in zip(("B", "C", "Detailed", "Figure14"), action + grades):
                        strict_gains[key] += delta
    return {"tasks": dict(counts), "net_changes_if_switching_on_joint_subset": dict(gains),
            "net_changes_after_excluding_any_action_loss": dict(strict_gains)}


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("SUPPORT_NUMERIC_ROWS.json").read_text())
    print(json.dumps(compare(rows), indent=2, sort_keys=True))
