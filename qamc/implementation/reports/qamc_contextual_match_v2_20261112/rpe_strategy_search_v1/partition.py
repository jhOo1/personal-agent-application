"""Group split of the frozen exposed development panel, without reading scores."""
from collections import Counter, defaultdict
import json
from random import Random
import unicodedata


FOLDS = ("train", "promotion", "held_development")
TARGET_GROUPS = (24, 10, 10)
STRATA = tuple((label, opened) for label in "ABC" for opened in (False, True))


def task_input(row):
    return json.loads(row["wires"]["COMMON"]["messages"][-1]["content"])


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def components(cards, sha):
    """Merge exact latent task repetitions before any search can read feedback."""
    parent = {row["group"]: row["group"] for row in cards.values()}

    def root(group):
        while parent[group] != group:
            group = parent[group]
        return group

    owners = {}
    for uid, row in sorted(cards.items()):
        data = task_input(row)
        task_key = sha([normalized(data["query"]), data["current_context"], data["facts"]])
        keys = [task_key, *(sha(wire) for wire in row["wires"].values())]
        for key in keys:
            other = owners.setdefault(key, row["group"])
            a, b = sorted((root(other), root(row["group"])))
            parent[b] = a
    buckets = defaultdict(list)
    for uid, row in sorted(cards.items()):
        buckets[root(row["group"])].append(uid)
    return dict(buckets)


def assign(cards, sha):
    buckets = components(cards, sha)
    groups = sorted(buckets)
    if len(groups) < 9:
        raise ValueError("Too few connected source groups for separate optimization and evaluation")
    count = len(groups)
    held = max(2, round(count * TARGET_GROUPS[2] / sum(TARGET_GROUPS)))
    sizes = (count - 2 * held, held, held)
    counts = {
        group: Counter((cards[uid]["stratum"], cards[uid]["history_open"])
                       for uid in members)
        for group, members in buckets.items()
    }
    totals = sum(counts.values(), Counter())
    if set(totals) != set(STRATA):
        raise ValueError("A label-by-activation stratum has no exposed records")
    rng = Random(118305)
    best = None
    for _ in range(12000):
        order = rng.sample(groups, count)
        left, right = sizes[0], sizes[0] + sizes[1]
        parts = tuple(tuple(sorted(part)) for part in (order[:left], order[left:right], order[right:]))
        error = 0
        for size, part in zip(sizes, parts):
            actual = sum((counts[g] for g in part), Counter())
            for key in STRATA:
                expected = totals[key] * size / count
                error += (actual[key] - expected) ** 2 / (expected + 1)
                # A mathematically impossible cell can still be retained and reported.
                error += 5 * (actual[key] == 0 and expected >= 1)
        key = (round(error, 12), parts)
        if best is None or key < best:
            best = key

    split = {
        fold: sorted(uid for group in part for uid in buckets[group])
        for fold, part in zip(FOLDS, best[1])
    }
    assert sum(map(len, split.values())) == len({uid for part in split.values() for uid in part}) == len(cards)
    report = {}
    for fold, uids in split.items():
        rows = [cards[uid] for uid in uids]
        counts = Counter((row["stratum"], row["history_open"]) for row in rows)
        report[fold] = {
            "tasks": len(rows),
            "positions": sum(row["positions"] for row in rows),
            "source_groups": len({row["group"] for row in rows}),
            "connected_groups": sizes[FOLDS.index(fold)],
            "strata": {f"{label}_{'open' if opened else 'closed'}": counts[label, opened]
                        for label, opened in STRATA},
        }
    return split, report
