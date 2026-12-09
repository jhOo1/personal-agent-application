"""Report aggregate native and model-audited comparisons without task identifiers."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path


ARMS = ("qamc-qwen", "rp-qwen", "qamc-gpt", "rp-gpt")
TRACKS = ("DetailedJudge", "Figure14Judge")
COMPARISONS = {
    "qamc_writer_change": ("qamc-qwen", "qamc-gpt"),
    "rp_writer_change": ("rp-qwen", "rp-gpt"),
    "gpt_packet_difference": ("rp-gpt", "qamc-gpt"),
    "qwen_packet_difference": ("rp-qwen", "qamc-qwen"),
}


def pair(rows):
    assigned = common = baseline = candidate = wins = losses = 0
    lower = upper = 0
    for a, b, cap in rows:
        assigned += cap
        lower += (b if b is not None else 0) - (a if a is not None else cap)
        upper += (b if b is not None else cap) - (a if a is not None else 0)
        if a is None or b is None:
            continue
        common += cap
        baseline += a
        candidate += b
        wins += b > a
        losses += b < a
    return dict(assigned=assigned, common=common, baseline=baseline, candidate=candidate,
                wins=wins, losses=losses, difference_bounds=[lower, upper])


def native(rows, track):
    cells = [(row["positions"], row["native"][track]) for row in rows]
    complete = [(n, grades) for n, grades in cells
                if all(grades[arm]["status"] == "OK" for arm in ARMS)]
    scores = {a: sum(g[a]["matched"] for _, g in complete) for a in ARMS}
    exact = {a: sum(g[a]["matched"] == n for n, g in complete) for a in ARMS}
    comparisons = {label: pair((grades[a].get("matched"), grades[b].get("matched"), n)
                               for n, grades in cells)
                   for label, (a, b) in COMPARISONS.items()}
    a, b, c, d = (scores[key] for key in ARMS)
    return dict(common_tasks=len(complete), common_positions=sum(n for n, _ in complete),
                quartet_match=scores, quartet_exact=exact, quartet_packet_interaction=(c-d)-(a-b) if complete else None,
                paired=comparisons)


def agreed(row, arm):
    verdicts = [review["grades"].get(arm) for review in row["audit"].values()]
    if len(verdicts) != 2 or None in verdicts:
        return dict(delivery=None, positions=[None] * row["positions"])
    a, b = verdicts
    def consensus(left, right):
        return left if left == right else None
    return dict(delivery=consensus(a["delivery"], b["delivery"]), positions=[
        consensus(x, y) for x, y in zip(a["positions"], b["positions"], strict=True)])


def joint(roles, result):
    values = [result["delivery"], *(p for r, p in zip(roles, result["positions"], strict=True) if r != "A")]
    return False if False in values else None if None in values else True


def behavior(rows, left, right):
    by_role = {r: [] for r in ("A", "B", "C", "delivery", "joint")}
    for row in rows:
        a, b = agreed(row, left), agreed(row, right)
        by_role["delivery"].append((a["delivery"], b["delivery"], 1))
        by_role["joint"].append((joint(row["roles"], a), joint(row["roles"], b), 1))
        for role, x, y in zip(row["roles"], a["positions"], b["positions"], strict=True):
            by_role[role].append((x, y, 1))
    return {label: pair(values) for label, values in by_role.items()}


def settle(root):
    freeze = json.loads((root / "FROZEN.json").read_bytes())
    private = json.loads((root / "SETTLED.json").read_bytes())
    assert private["rows"].keys() == freeze["active"].keys()
    rows = list(private["rows"].values())
    assert len(rows) == 8 and private["enrolled"] == freeze["enrolled"] == 35
    return dict(enrolled=private["enrolled"], active=len(rows), roles={
        key: sum(row["roles"].count(key) for row in rows) for key in "ABC"
    }, writer_status={
        arm: dict(Counter(row["generation"][arm] for row in rows)) for arm in ARMS[2:]
    }, native={name: native(rows, name) for name in TRACKS},
        behavior={label: behavior(rows, *arms) for label, arms in COMPARISONS.items()},
        audit=dict(Counter(a["status"] for row in rows for a in row["audit"].values())),
        ledger=private["ledger"])


if __name__ == "__main__":
    options = ArgumentParser(description=__doc__)
    options.add_argument("private_root", type=Path)
    print(json.dumps(settle(options.parse_args().private_root), indent=2, sort_keys=True))
