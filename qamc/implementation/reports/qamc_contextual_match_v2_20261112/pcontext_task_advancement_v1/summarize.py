"""Reproduce public score and cost summaries without printing answers or case IDs."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from advancement import ARMS
from trial import DIMENSIONS, PRIVATE, accounting, read


def data(rows):
    cases = defaultdict(dict)
    for row in rows:
        key = row["root"], row["case"], row["draw"]
        if row["arm"] in cases[key]:
            raise ValueError("duplicate observation")
        cases[key][row["arm"]] = row
    assert all(pair.keys() == set(ARMS) for pair in cases.values())

    def summarize(keys):
        margins = []
        bounds = [0, 0]
        group_diff = defaultdict(list)
        per_arm = defaultdict(Counter)
        dims = {arm: defaultdict(list) for arm in ARMS}
        flags = {arm: Counter() for arm in ARMS}
        for key in keys:
            pair = cases[key]
            points = []
            for arm, row in pair.items():
                stat = per_arm[arm]
                stat["assigned"] += 1
                stat["usable_answers"] += row["answer"] is not None
                stat["exact_boundary_matches"] += row["boundary_match"] is True
                stat["plan_errors"] += row["plan_error"] is not None
                grade = row["score"]
                stat["scored"] += grade is not None
                score = grade["score"] if grade is not None else None
                points.append((arm, score))
            p = dict(points)
            control, candidate = (p[a] for a in ARMS)
            bounds[0] += (candidate if candidate is not None else 0) - (control if control is not None else 1)
            bounds[1] += (candidate if candidate is not None else 1) - (control if control is not None else 0)
            if control is None or candidate is None:
                continue
            gap = candidate - control
            margins.append(gap)
            group_diff[key[0]].append(gap)
            for arm, row in pair.items():
                grade = row["score"]
                per_arm[arm]["paired_score_sum"] += grade["score"]
                per_arm[arm]["paired_verified"] += grade["verdict"] == "VERIFIED"
                per_arm[arm]["paired_full_credit"] += grade["score"] == 1
                for k, value in grade["dimensions"].items():
                    dims[arm][k].append(value)
                flags[arm].update(grade["failures"])
        return dict(
            assigned=len(keys),
            paired=len(margins),
            wins_losses_ties=[sum(x > 0 for x in margins), sum(x < 0 for x in margins), sum(x == 0 for x in margins)],
            per_arm=per_arm,
            per_persona_sum_difference={k: round(sum(v),6) for k,v in sorted(group_diff.items())},
            all_allocated_mean_effect_bounds=[round(x/len(keys),6) for x in bounds] if keys else None,
            dimensions={a: {d: {"sum": sum(v[d]), "n": len(v[d])} for d in DIMENSIONS if d in v}
                        for a,v in dims.items()},
            returned_penalty_flags=flags,
        )

    draws = {key[2] for key in cases}
    result = {
        "completed_draw_count": len(draws),
        "overall": summarize(list(cases)),
        "answer_only": summarize([k for k,p in cases.items() if p["GENERAL"]["stratum"] == "answer_only"]),
        "other": summarize([k for k,p in cases.items() if p["GENERAL"]["stratum"] == "other"]),
        "both_plans_valid": summarize([k for k, p in cases.items() if all(not r["plan_error"] for r in p.values())]),
        "by_draw": {i: summarize([k for k in cases if k[2] == i]) for i in sorted(draws)},
    }
    result["pass3"] = None
    if draws == {1,2,3}:
        verdicts = {arm: Counter() for arm in ARMS}
        for root, uid in sorted({(k[0], k[1]) for k in cases}):
            for arm in ARMS:
                values = [cases[root,uid,d][arm]["score"] for d in (1,2,3)]
                if any(v is not None and v["score"] < 1 for v in values):
                    verdict = "fail"
                else:
                    verdict = "pass" if all(v is not None for v in values) else "unknown"
                verdicts[arm][verdict] += 1
        result["pass3"] = verdicts
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    rows = [row for p in sorted(PRIVATE.glob("DRAW*_SETTLED.json")) for row in read(p)]
    verification = read(PRIVATE / "AUTHOR_ELIGIBILITY.json")
    eligible = [r for r in rows if verification[r["root"]]["verdicts"][r["case"]] != "REJECTED"]
    print(json.dumps({"all_initially_allocated": data(rows), "author_eligible": data(eligible),
                      "usage": accounting()}, sort_keys=True, indent=2))
