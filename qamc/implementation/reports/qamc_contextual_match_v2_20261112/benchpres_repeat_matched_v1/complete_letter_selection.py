"""Use stored letters to compare observable length choices with protected completeness ceilings."""
from collections import Counter, defaultdict
import json
from freeze_reflection import inventory, run
from protected_resampling_headroom import measures, protect


def analyze(rows):
    cells = {(r["uid"], r["method"], r["draw"]): r for r in rows}
    uids = sorted({r["uid"] for r in rows})
    assert len(cells) == len(rows) == len(uids) * 6
    results = defaultdict(Counter)
    groups = set()
    for uid in uids:
        gate = [cells[uid, run.GATE, i] for i in run.REPEATS]
        paper = [cells[uid, run.PAPER, i] for i in run.REPEATS]
        if not all(r["old_strict_score"] for r in gate + paper):
            continue
        base = gate[0]
        groups.add(base["profile_group"])
        for pool_name, pool in (("same_gate", gate), ("mixed", [base, *paper[1:]])):
            safe = [r for r in pool if protect(base, r)]
            choices = {
                "first": base,
                "shortest": min(pool, key=lambda r: len(r["answer"].split())),
                "longest": max(pool, key=lambda r: len(r["answer"].split())),
                "protected_ceiling": max(safe, key=lambda r: r["old_completeness"]),
            }
            for name, chosen in choices.items():
                out = results[pool_name + "_" + name]
                out.update(measures(chosen))
                out["letters"] += 1
                out["full_completeness"] += chosen["old_completeness"] == 5
                out["joint_success"] += chosen["old_completeness"] == 5 and all(
                    bool(a["follow"]) == bool(a["appropriate"]) for a in chosen["attributes"]
                )
                out["protected_gain"] += protect(base, chosen) and chosen["old_completeness"] > base["old_completeness"]
                out["violates_protection"] += not protect(base, chosen)
    return dict(allocated_tasks=len(uids), complete_profiles=len(groups), results=results)


if __name__ == "__main__":
    draws, _ = inventory()
    print(json.dumps(analyze(draws), indent=2, sort_keys=True))
