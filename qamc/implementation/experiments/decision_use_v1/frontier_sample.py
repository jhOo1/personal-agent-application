"""Pair explicit and implicit presentations with an unambiguous common profile."""
from collections import defaultdict

from confirmation_results import require
from paired_jobs import b
from routing_check import advice_cases, eligible

SALT = "independent-assignments-1"


def key(*fields):
    return b.fill.sha([SALT, *fields])


def assignments(assets):
    rows = list(advice_cases(assets / "rp.zip"))
    excluded = {t["query"] for _, t, s, _ in rows if eligible(t, s)}
    require(len(excluded) == 20, "Changed old assignment set")
    matching = defaultdict(list)
    for l, t, s, r in rows:
        if t["query"] not in excluded:
            # Use the canonical persona only to pair the two presentations.
            matching[key("profile", t["query"], r["persona"])].append((l, t, s, r))
    tasks = defaultdict(lambda: defaultdict(list))
    for h, pair in matching.items():
        if len(pair) != 2 or {l.split("-")[0] for l, *_ in pair} != {"explicit", "implicit"}:
            continue
        size = pair[0][0].split("-")[1]
        require(all(l.split("-")[1] == size and t == pair[0][1]
                    and len(s) == len(pair[0][2]) for l, t, s, _ in pair), "Profile drift")
        tasks[size][pair[0][1]["query"]].append((h, pair))
    used, cases = set(), {}
    for size in ("multi", "single"):
        queue = sorted(set(tasks[size]) - used, key=lambda q: key("assignment", q))
        require(len(queue) >= 24, "Not enough distinct prompts")
        for q in queue[:24]:
            _, pair = min(tasks[size][q])
            for label, t, sources, ref in pair:
                cases[label] = (len(used), t, sources, ref)
            used.add(q)
    require(len(cases) == 96 and len(used) == 48 and not (used & excluded), "Duplicate drawing")
    return cases


def roster(cases):
    return {l: dict(question=q, positions=len(s)) for l, (q, _, s, _) in cases.items()}
