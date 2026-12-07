"""Retrospective upper bounds; scores and reviewer flags are offline outcomes."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from replay import development_rows, measure, read
from unsupported_number_choice import read_ballots


def ceilings(repo, private):
    ballots = read_ballots(private)
    outcomes = defaultdict(Counter)
    gaps = Counter()
    profile_gaps = defaultdict(Counter)
    assigned = 0
    for _, info, card, rows in development_rows(repo):
        assigned += 1
        if not all(row and row.get("score") for row in rows.values()):
            continue
        arms = ("hybrid", "formatted")
        bodies = [rows[a]["answer"] for a in arms]
        _, flags = ballots.pop((card["task"]["query"], *bodies))
        passed = [bool(measure(rows[a]["score"])["joint"]) for a in arms]
        clean = [not flags[a] for a in arms]
        both = [p and c for p, c in zip(passed, clean)]
        for name, condition in (("joint",passed), ("unflagged",clean), ("same_draft_both",both)):
            state = {(True, True):"both", (True, False):"hybrid_only",
                     (False, True):"formatted_only", (False, False):"neither"}[tuple(condition)]
            outcomes[name][state] += 1
        if not any(both):
            if any(passed) and any(clean):
                reason = "requirements_met_by_different_drafts"
            elif any(passed):
                reason = "all_flagged_some_pass"
            elif any(clean):
                reason = "neither_pass_some_unflagged"
            else:
                reason = "neither_pass_and_both_flagged"
            gaps[reason] += 1
            profile_gaps[info["group"]][reason] += 1
    assert not ballots
    n = sum(outcomes["same_draft_both"].values())
    assert sum(gaps.values()) == outcomes["same_draft_both"]["neither"]
    return dict(assigned=assigned, paired=n, paired_outcomes=outcomes,
                no_candidate_reason=gaps,
                affected_profile_counts={r:sum(row[r]>0 for row in profile_gaps.values()) for r in gaps})


if __name__ == "__main__":
    print(json.dumps(ceilings(*map(Path,sys.argv[1:])), indent=2))
