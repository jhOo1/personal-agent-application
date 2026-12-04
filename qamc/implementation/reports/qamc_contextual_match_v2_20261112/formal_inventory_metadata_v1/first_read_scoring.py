"""Score fixed paired assignments, preserving incomplete deliveries and unequal group sizes."""
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import argparse


def summarize(roster, scores):
    if not roster or any(not isinstance(g, str) or not g for g in roster.values()):
        raise ValueError("Need a complete task-to-group assignment")
    arms = ("QAMC", "RP")
    if set(scores) != set(arms) or any(set(scores[a]) - set(roster) for a in arms):
        raise ValueError("Unexpected arm or assignment")
    groups = defaultdict(list)
    paired = []
    for uid, group in roster.items():
        values = [scores[a].get(uid) for a in arms]
        if any(v is not None and (type(v) is not int or v not in (0,1)) for v in values):
            raise ValueError("Scores must be 0, 1 or null")
        groups[group].append(values)
        if None not in values:
            paired.append(tuple(values))

    def difference(bounds):
        # Per-arm bounds are [known successes, successes including all missing].
        left, right = bounds
        return (left[0] - right[1], left[1] - right[0])

    joint, per_task = [[], []], [[], []]
    for rows in groups.values():
        means, whole = [], []
        for column in zip(*rows):
            n = len(column)
            means.append([Fraction(column.count(1), n), Fraction(n-column.count(0), n)])
            whole.append([int(all(v==1 for v in column)), int(0 not in column)])
        for target, bounds in ((per_task,means),(joint,whole)):
            for values,bound in zip(target,difference(bounds)):
                values.append(bound)
    return dict(assigned=len(roster), groups=len(groups), common=len(paired),
                paired_wins=sum(a>b for a,b in paired), paired_losses=sum(a<b for a,b in paired),
                paired_ties=sum(a==b for a,b in paired),
                missing={a:sum(scores[a].get(u) is None for u in roster) for a in arms},
                group_equal_match_difference=[str(sum(v)/len(v)) for v in per_task],
                all_members_pass_difference_in_groups=[sum(v) for v in joint])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paired_data",type=Path,help="JSON with roster and scores")
    args=parser.parse_args()
    print(json.dumps(summarize(**json.loads(args.paired_data.read_bytes())),indent=2))
