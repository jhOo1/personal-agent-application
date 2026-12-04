"""Post hoc group sensitivity on frozen grades, without reading tasks or answers."""
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import sys


def summarize(ledger, expected):
    labels, groups, outcomes = (ledger[k] for k in ("labels", "groups", "outcomes"))
    assert labels.keys() == groups.keys() == outcomes.keys()
    report = {}
    for label in ("A", "B", "C"):
        grouped = defaultdict(list)
        common = wins = losses = 0
        for uid, target in labels.items():
            if target != label:
                continue
            left, right = (outcomes[uid][arm]["match"] for arm in ("QAMC", "RP"))
            assert all(v is None or type(v) is int and v in (0, 1) for v in (left, right))
            if None not in (left, right):
                common += 1
                wins += left > right
                losses += left < right
            low = (0 if left is None else left) - (1 if right is None else right)
            high = (1 if left is None else left) - (0 if right is None else right)
            grouped[groups[uid]].append((low, high))
        ref = expected["by_author_label"][label]
        assert (sum(map(len, grouped.values())), common, wins, losses) == tuple(
            ref[k] for k in ("assigned", "common", "wins", "losses"))
        intervals = [tuple(Fraction(sum(values), len(rows)) for values in zip(*rows))
                     for rows in grouped.values()]
        n = len(intervals)
        lower, upper = map(sum, zip(*intervals))
        report[label] = dict(assignments=ref["assigned"], groups=n,
            group_equal_bounds=[str(lower/n), str(upper/n)],
            omit_any_one_group_bounds=[str(min((lower-lo)/(n-1) for lo,_ in intervals)),
                                       str(max((upper-hi)/(n-1) for _,hi in intervals))],
            certainly_positive_groups=sum(lo>0 for lo,_ in intervals),
            certainly_negative_groups=sum(hi<0 for _,hi in intervals))
    return report


if __name__ == "__main__":
    reference = Path(__file__).with_name("FIRST_READ_RESULTS.json")
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_bytes()),
                               json.loads(reference.read_bytes())), indent=2))
