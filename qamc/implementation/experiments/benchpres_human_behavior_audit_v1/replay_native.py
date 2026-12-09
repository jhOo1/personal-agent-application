"""Recompute the archived model grades with the emphasis criterion omitted."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

from build_packet import ARMS, NAME, RUNS, enroll, hide_emphasis, read


def score_without_emphasis(score):
    totals = Counter(complete=score["task_completeness"])
    for decision in score["decisions"]:
        if "bold text" in decision["preference"].lower():
            continue
        follows = decision["label"] == "follow"
        if decision["appropriate"]:
            totals.update(applicable=1, appropriate_applied=int(follows))
        else:
            totals.update(inapplicable=1, misuse=int(follows))
    totals["joint"] = int(totals["complete"] == 5 and totals["misuse"] == 0
                          and totals["applicable"] == totals["appropriate_applied"])
    return totals


def analyze(run):
    verified = enroll(run)
    scores = {}
    displayed = {}
    groups = {}
    for arm, folder in {**ARMS, "NAME_ONLY": NAME}.items():
        rows = read(run / folder / "private/SETTLED.json")["rows"]
        scored_rows = {row["uid"]: row for row in rows if row["method"] == arm and row["score"]}
        scores[arm] = {uid: score_without_emphasis(row["score"]) for uid, row in scored_rows.items()}
        if arm != "NAME_ONLY":
            displayed[arm] = {uid: hide_emphasis(row["answer"]) for uid, row in scored_rows.items()}
        if arm == "WITHDRAW":
            groups = {row["uid"]: row["group"] for row in rows if row["method"] == arm}
    paired = set.intersection(*(set(rows) for rows in scores.values()))
    assert len(paired) == len(verified) == 29
    assert len({groups[uid] for uid in paired}) == 8
    totals = {arm: dict(sum((rows[uid] for uid in paired), Counter()))
              for arm, rows in scores.items() if arm != "NAME_ONLY"}
    comparisons = {}
    for control in ("THREE", "FULL", "EMPTY"):
        delta_counts = Counter()
        shared_counts = Counter()
        group_net = defaultdict(int)
        for uid in paired:
            difference = scores["WITHDRAW"][uid]["joint"] - scores[control][uid]["joint"]
            delta_counts[difference] += 1
            if displayed["WITHDRAW"][uid] == displayed[control][uid]:
                shared_counts[difference] += 1
            group_net[groups[uid]] += difference
        comparisons[control] = {"selected_wins": delta_counts[1], "control_wins": delta_counts[-1],
                                "ties": delta_counts[0], "profile_net": sorted(group_net.values()),
                                "identical_displayed_pairs": shared_counts.total(),
                                "identical_pairs_with_discordant_joint_grade": shared_counts[1] + shared_counts[-1],
                                "distinct_selected_wins": delta_counts[1] - shared_counts[1],
                                "distinct_control_wins": delta_counts[-1] - shared_counts[-1],
                                "distinct_ties": delta_counts[0] - shared_counts[0]}
    return {"assignments": len(paired), "profiles": 8, "totals": totals,
            "selected_comparisons": comparisons, "new_model_requests": 0}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.research / RUNS), indent=2, sort_keys=True))
