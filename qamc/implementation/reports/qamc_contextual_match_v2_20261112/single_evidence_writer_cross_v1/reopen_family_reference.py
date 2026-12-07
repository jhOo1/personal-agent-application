"""Enumerate every equally frequent query-family reopening on archived writer outcomes."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import random
import sys

from blind_reopen import read


def evaluate(repo):
    here = Path(__file__).resolve().parent
    base = here.parent.name
    tasks = read(repo/"reports"/base/"rpeval_reserved_development_v1/PUBLIC_TASKS.json")
    rows = {r["uid"]: r for r in read(repo/"runs"/base/here.name/"private/SETTLED.json")["rows"]}
    ids = list(tasks)
    assert len(ids) == 16 and set(ids) == set(rows) and all("/reserve_dev_v1/" in u for u in ids)
    random.Random(317).shuffle(ids)
    votes = read(here/"BLIND_REOPEN_DECISIONS.json")
    assert len(votes) == len(ids)
    groups = defaultdict(list)
    for uid, vote in zip(ids, votes):
        groups[tasks[uid]["query"]].append((rows[uid]["scores"], vote))
    families = list(groups.values())
    assert len(families) == 8 and all(len(g) == 2 for g in families)
    assert all(g[0][1] == g[1][1] for g in families)
    opened = {i for i, g in enumerate(families) if g[0][1]}
    assert len(opened) == 6
    results = {}
    for writer in ("native", "rp"):
        def score(open_groups):
            total = n = 0
            for i, g in enumerate(families):
                for scores, _ in g:
                    old, full = (scores[writer+"_"+e] for e in ("deployed_exposure", "full"))
                    if old is not None and full is not None:
                        total += full if i in open_groups else old
                        n += 1
            return total, n
        observed, n = score(opened)
        histogram = Counter(score(s)[0] for s in combinations(range(len(families)), len(opened)))
        previous = read(here/"BLIND_REOPEN_RESULTS.json")[writer]["all"]
        assert (observed, n) == (previous["reader"], previous["common"])
        results[writer] = dict(common=n, observed=observed, schedules=sum(histogram.values()),
                               strictly_better=sum(v for k,v in histogram.items() if k > observed),
                               tied=histogram[observed], histogram=dict(sorted(histogram.items())))
    return results


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
