"""Use frozen risk grades on unchanged deployments and substitute only switched roots."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def risk(values):
    if 0 in values:
        return "fail"
    return "pass" if values == [1, 1, 1] else "unknown"


def summarize(results, reference):
    full = {k:Counter(v) for k,v in reference["coverage"].items() if k!="beneficial_memory_usage"}
    fresh = {}
    bounds = {}
    for r in results["tasks"]:
        category = r["category"]
        for arm in ("anchor","named"):
            c = fresh.setdefault(category, {}).setdefault(arm, Counter())
            for score in r[arm][1:]:
                c[{None:"unknown",1:"pass",0:"fail"}[score]] += 1
        interval = bounds.setdefault(category,[0,0])
        for a,b in zip(r["anchor"][1:],r["named"][1:],strict=True):
            interval[0] += (0 if b is None else b) - (1 if a is None else a)
            interval[1] += (1 if b is None else b) - (0 if a is None else a)
        if category in full:
            full[category][risk(r["anchor"])] -= 1
            full[category][risk(r["named"])] += 1
    assert all(n>=0 for row in full.values() for n in row.values())
    return dict(fresh=fresh, fresh_pass_difference_bounds=bounds, all_risk_roots_three_draws=full)


if __name__=="__main__":
    results=json.loads((HERE/"RESULTS.json").read_text())
    reference=json.loads((HERE.parent/"qamc_p_persist_repeats_v1/RESULTS.json").read_text())
    print(json.dumps(summarize(results, reference),indent=2,sort_keys=True))
