"""Compute public aggregates only from the private, frozen settlement."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path


ARMS = ("archived", "plain", "guarded")
TRACKS = ("DetailedJudge", "Figure14Judge")


def read(path):
    return json.loads(path.read_bytes())


def pair(values):
    counts = Counter()
    lower, upper = 0, 0
    for reference, treatment, identical, capacity in values:
        counts["assigned"] += capacity
        if reference is not None and treatment is not None:
            counts.update(complete=capacity, reference=reference, guarded=treatment,
                          wins=treatment > reference, losses=treatment < reference)
        if identical:
            continue
        lower += (treatment if treatment is not None else 0) - (
            reference if reference is not None else capacity)
        upper += (treatment if treatment is not None else capacity) - (
            reference if reference is not None else 0)
    return dict(counts), [lower, upper]


def agreement(row, arm):
    grades = [readout["grades"].get(arm) for readout in row["audit"].values()]
    if len(grades) != 2 or None in grades:
        return None, [None] * row["positions"]
    return (
        grades[0]["delivery"] if grades[0]["delivery"] == grades[1]["delivery"] else None,
        [x if x == y else None for x, y in zip(grades[0]["positions"],
                                             grades[1]["positions"], strict=True)],
    )


def full_delivery(row, arm):
    delivery, positions = agreement(row, arm)
    predicates = [delivery, *(value for role, value in zip(row["roles"], positions, strict=True)
                             if role != "A")]
    return False if False in predicates else None if None in predicates else True


def paired_behavior(rows, reference):
    facets = {role: [] for role in ("A", "B", "C", "delivery", "joint")}
    for row in rows:
        identical = row.get("identical", False) and reference == "plain"
        old_delivery, old = agreement(row, reference)
        new_delivery, new = agreement(row, "guarded")
        facets["delivery"].append((old_delivery, new_delivery, identical, 1))
        facets["joint"].append((full_delivery(row, reference),
                                full_delivery(row, "guarded"), identical, 1))
        for role, previous, candidate in zip(row["roles"], old, new, strict=True):
            facets[role].append((previous, candidate, identical, 1))
    return {name: dict(paired=summary, difference_bounds=bounds)
            for name, pairs in facets.items() for summary, bounds in [pair(pairs)]}


def native(rows, track):
    complete = [r for r in rows
                if all(r["native"][track][a]["status"] == "OK" for a in ARMS)]
    by_arm = {arm: dict(match=sum(r["native"][track][arm]["matched"] for r in complete),
                        full_match=sum(r["native"][track][arm]["matched"] == r["positions"]
                                       for r in complete))
              for arm in ARMS}
    comparisons = {}
    for control in ARMS[:2]:
        totals, bounds = pair((r["native"][track][control].get("matched"),
                               r["native"][track]["guarded"].get("matched"),
                               control == "plain" and r.get("identical", False), r["positions"])
                              for r in rows)
        comparisons[control] = dict(paired=totals, difference_bounds=bounds)
    return dict(tasks=len(complete), positions=sum(r["positions"] for r in complete), arms=by_arm,
                guarded_comparison=comparisons,
                missing={arm: dict(Counter(r["native"][track][arm]["status"] for r in rows))
                         for arm in ARMS})


def settlement(root):
    frozen = read(root / "FROZEN.json")
    private = read(root / "SETTLED.json")
    rows = list(private["rows"].values())
    assert set(private["rows"]) == set(frozen["active"])
    assert len(rows) == 8 and private["enrolled"] == frozen["enrolled"] == 35
    behaviors = {arm: paired_behavior(rows, arm) for arm in ARMS[:2]}
    natives = {track: native(rows, track) for track in TRACKS}
    return dict(
        all_development_tasks=private["enrolled"], active_tasks=len(rows),
        active_positions=dict(Counter(role for row in rows for role in row["roles"])),
        proposal_status=dict(Counter(r["status"] for r in rows)),
        accepted=sum(r.get("guard_accepted", False) for r in rows),
        exact_ties=sum(r.get("identical", False) for r in rows),
        changed=sum(r.get("identical") is False for r in rows),
        actions=dict(Counter({k: sum(r.get("changes", {}).get(k, 0) for r in rows)
                              for k in ("conditional", "excluded", "confirmed")})),
        native=natives, behavior=behaviors, ledger=private["ledger"],
        audit_status=dict(Counter(r["status"] for row in rows for r in row["audit"].values())),
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private_run", type=Path)
    args = parser.parse_args()
    print(json.dumps(settlement(args.private_run), indent=2, sort_keys=True))
