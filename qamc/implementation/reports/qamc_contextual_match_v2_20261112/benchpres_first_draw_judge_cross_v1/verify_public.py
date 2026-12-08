"""Recompute paired release-template grades using anonymous verdicts only."""

from collections import Counter
import json
from pathlib import Path


MODELS = ("Qwen", "GPT41")
ARMS = ("qamc_render", "enhanced")
STRATA = ("brevity", "factual_or_observer", "other")


def pairs(rows, model, mode):
    outcomes = [tuple(row["verdicts"][model][arm][mode] for arm in ARMS) for row in rows]
    counts = Counter((left, right) for left, right in outcomes if None not in (left, right))
    report = dict(counts={
        "paired": sum(counts.values()),
        "qamc_render": counts[True, True] + counts[True, False],
        "enhanced": counts[True, True] + counts[False, True],
        "left_only": counts[True, False], "right_only": counts[False, True],
        "tie": counts[True, True] + counts[False, False],
    }, net_all_assigned_bounds=[
        sum((left is True) - (right is not False) for left, right in outcomes),
        sum((left is not False) - (right is True) for left, right in outcomes),
    ])
    if not counts:
        report["counts"] = {}
    return report


def verify(result):
    rows = result["rows"]
    assert len(rows) == result["assignment"] == 49
    assert Counter(row["stratum"] for row in rows) == dict(zip(STRATA, (9, 18, 22)))
    assert all(set(row) == {"phase", "stratum", "verdicts"} for row in rows)
    assert all(row["phase"] in {"archive", "fresh"} for row in rows)
    assert sum(result["status"].values()) == result["issued"]
    assert sum(cell["new_dispatch_slots"] for cell in result["stats"].values()) == result["issued"]
    for row in rows:
        for grades in row["verdicts"].values():
            for grade in grades.values():
                assert set(grade) == {"status", "strict", "printed"}
                assert all(grade[mode] is None or type(grade[mode]) is bool for mode in ("strict", "printed"))
                if grade["strict"] is not None:
                    assert grade["strict"] == grade["printed"]
    for mode, summary in result["summary"].items():
        common = [row for row in rows if all(row["verdicts"][model][arm][mode] is not None
                                             for model in MODELS for arm in ARMS)]
        assert summary["assigned"] == len(rows) and summary["common"] == len(common)
        for model in MODELS:
            views = {"all": rows, "common": common}
            views.update({name: [row for row in rows if row["stratum"] == name] for name in STRATA})
            assert all(pairs(group, model, mode) == summary["views"][model][name]
                       for name, group in views.items())
        for arm in ARMS:
            agreement = sum(row["verdicts"]["Qwen"][arm][mode] == row["verdicts"]["GPT41"][arm][mode]
                            for row in common)
            assert agreement == summary["agreement"][arm]


if __name__ == "__main__":
    verify(json.loads(Path(__file__).with_name("RESULTS.json").read_bytes()))
    print("Reproduced release-template paired grades and missing-label bounds for 49 slots.")
