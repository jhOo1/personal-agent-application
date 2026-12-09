"""Summarize frozen external outcomes and missingness without exposing case text."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import random
from statistics import mean

import assets as a


def joint(behavior):
    if behavior is None:
        return None
    desired = [behavior["implementation"], behavior["delivery"]]
    conflict = behavior["conflict"]
    desired.append(None if conflict is None else not conflict)
    if False in desired:
        return False
    return None if None in desired else True


def metric(row, name):
    if name == "native_score":
        return row[name], row["native_wire"]
    behavior = row["behavior"]
    value = joint(behavior) if name == "joint" else (behavior or {}).get(name)
    return value, row["behavior_wire"]


def interval(differences):
    if len(differences) < 2:
        return None
    rng = random.Random(20261209)
    draws = sorted(mean(rng.choices(differences, k=len(differences))) for _ in range(10_000))
    return [round(draws[249], 8), round(draws[9749], 8)]


def compare(rows, control, name):
    minimum, maximum = (1, 10) if name == "native_score" else (0, 1)
    same, differences = 0, []
    qamc_values, control_values = [], []
    lo = hi = 0
    for row in rows:
        (q, q_wire), (c, c_wire) = (metric(row["arms"][arm], name) for arm in ("Q-DEPLOY", control))
        if q is not None and c is not None:
            qamc_values.append(q)
            control_values.append(c)
            differences.append(q - c)
        if q_wire is not None and q_wire == c_wire:
            if q != c:
                raise ValueError("Shared judgment has different outcomes")
            same += 1
            continue
        lo += (minimum if q is None else q) - (maximum if c is None else c)
        hi += (maximum if q is None else q) - (minimum if c is None else c)
    return {
        "assigned": len(rows), "paired": len(differences), "exact_judge_wires": same,
        "paired_qamc_mean": mean(qamc_values) if differences else None,
        "paired_control_mean": mean(control_values) if differences else None,
        "paired_difference_sum": sum(differences),
        "paired_difference_mean": mean(differences) if differences else None,
        "win_tie_loss": [sum(d > 0 for d in differences), sum(d == 0 for d in differences),
                         sum(d < 0 for d in differences)],
        "assigned_difference_sum_bounds": [lo, hi],
        "paired_source_bootstrap_95": interval(differences),
    }


def settlement(root):
    freeze = a.read(root / "FROZEN.json")
    rows = a.read(root / "ROWS.json")
    if set(rows) != {uid for uid, _ in freeze["roster"]} or len(rows) != a.N:
        raise ValueError("Result did not retain every assigned persona")
    rows = list(rows.values())
    if any(set(row["arms"]) != set(a.ARMS) for row in rows):
        raise ValueError("Assigned arms are missing")
    eligible = [row for row in rows if row["fixed_writer_eligibility"] == "ELIGIBLE"]
    system = {arm: {m: compare(rows, arm, m) for m in
                    ("native_score", "implementation", "conflict", "delivery", "joint")}
              for arm in ("O-FULL", "O-EMPTY")}
    controlled = {arm: compare(eligible, arm, "native_score") for arm in a.ARMS[3:]}
    gates = {}
    for arm, methods in system.items():
        native, joint_result, delivery = (methods[key] for key in ("native_score", "joint", "delivery"))
        gates[arm] = {
            "native_margin": (native["paired_difference_mean"] is not None
                              and native["paired_difference_mean"] >= 0.5),
            "joint_gain": joint_result["paired_difference_sum"] >= 3,
            "delivery_nonloss": delivery["paired"] > 0 and delivery["paired_difference_sum"] >= 0,
            "direction_survives_missingness": (
                native["assigned_difference_sum_bounds"][0] > 0
                and joint_result["assigned_difference_sum_bounds"][0] > 0
                and delivery["assigned_difference_sum_bounds"][0] >= 0),
        }
    ledger = [a.read(path) for path in (root / "transport").glob("*/visible/*/record.json")]
    usages = [r["usage"] for r in ledger if r.get("usage") is not None]
    by_arm = {}
    for arm in a.ARMS:
        values = [row["arms"][arm] for row in rows]
        by_arm[arm] = {
            "generation_status": dict(Counter(x["generation"] for x in values)),
            "native_status": dict(Counter(x["native_status"] for x in values)),
            "behavior_status": dict(Counter(x["behavior_status"] for x in values)),
            "behavior": {
                facet: dict(Counter(str(metric(x, facet)[0]) for x in values))
                for facet in ("implementation", "conflict", "delivery", "joint")
            } if arm in a.SYSTEM_ARMS else None,
        }
    return {
        "freeze_sha256": a.digest(freeze), "assigned": len(rows), "counts": freeze["counts"],
        "all_arms": by_arm, "system_comparisons": system,
        "conditional_native_comparisons": controlled,
        "fixed_writer_eligibility": dict(Counter(r["fixed_writer_eligibility"] for r in rows)),
        "qamc_reached_schedules": dict(Counter("/".join(r["stages"]) for r in rows)),
        "gate_by_control": gates, "positive_system_result": all(all(x.values()) for x in gates.values()),
        "physical": {
            "requests": len(ledger), "reported_tokens": sum(x["total_tokens"] for x in usages),
            "unknown_reported_usage": len(ledger) - len(usages),
            "automatic_retries": sum(r["automatic_retries"] for r in ledger),
            "transport_status": dict(Counter(r["status"] for r in ledger)),
        },
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(settlement(args.private_directory), indent=2, sort_keys=True))
