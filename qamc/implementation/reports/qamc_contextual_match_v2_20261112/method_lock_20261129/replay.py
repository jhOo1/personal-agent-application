"""Read two existing exposed archives, emit only aggregates. No model or network."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from policy import endpoint, THRESHOLDS

BASE = "IPE_C"
KEYS = ("OPB", "UPB", "FM")


def load(path):
    raw = path.read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def prepare(panel, estimates):
    ranks = {r["uid"]: r["policies"] for r in estimates["rows"]}
    if len(ranks) != len(estimates["rows"]):
        raise ValueError("Duplicate estimate")
    cases = []
    for row in panel["rows"]:
        grades = row["scores"]
        labels = row["labels"]
        if not labels or any((s.get("grade") or {}).get("match") is None
                             for s in grades.values()):
            continue
        if any(s["grade"]["match"]["positions"] != len(labels) for s in grades.values()):
            continue
        policies = ranks.get(row["uid"])
        routes = [BASE] * len(THRESHOLDS)
        if policies:
            ipe, mle = (policies[k]["policy"] for k in ("IPE_ONLY", "MLE_ONLY"))
            routes = [endpoint(ipe, mle, t) for t in THRESHOLDS]
            if grades[routes[0]] != grades[BASE]:
                raise ValueError("Frozen IPE-C differs from the reconstructed endpoint")
        group = row["source_group"]
        if not group:
            raise ValueError("Missing source group")
        stratum = "contains_C" if "C" in labels else "only_B" if "B" in labels else "all_A"
        cases.append((group, stratum, [grades[k]["grade"] for k in routes], routes))
    return cases


def fit(cases):
    return max(range(len(THRESHOLDS)), key=lambda i: sum(c[2][i]["match"]["matched"] for c in cases))


def evaluate(cases, by_group):
    strata, delta = defaultdict(Counter), Counter()
    switches = 0
    for group, stratum, grades, routes in cases:
        index = by_group[group]
        switches += routes[index] != routes[0]
        selected, baseline = grades[index], grades[0]
        delta[group] += selected["match"]["matched"] - baseline["match"]["matched"]
        for sub in ("all", stratum):
            acc = strata[sub]
            acc.update({"tasks": 1, "positions": selected["match"]["positions"],
                        "match": selected["match"]["matched"]})
            for k in KEYS:
                acc[k] += selected[k]
    return {"strata": strata, "switched": switches, "groups_win_tie_loss":
            [sum(x > 0 for x in delta.values()), sum(x == 0 for x in delta.values()),
             sum(x < 0 for x in delta.values())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_reports", type=Path)
    base = parser.parse_args().private_reports
    panel, hp = load(base / "ipe_c_two_endpoint_completion_v1/RESULTS.json")
    estimates, he = load(base / "rpeval_formal_multi_coverage_v1/RPR_RANK_FUSION_AUDIT_300.json")
    cases = prepare(panel, estimates)
    groups = sorted({c[0] for c in cases})
    oof = {}
    for g in groups:
        oof[g] = fit([c for c in cases if c[0] != g])
    full = fit(cases)
    original = evaluate(cases, dict.fromkeys(groups, 0))
    ref = panel["summary"]["all"]["paired"]
    for k in ("match", *KEYS):
        if original["strata"]["all"][k] != ref[k]["values"][BASE]:
            raise ValueError("Original score mismatch: " + k)
    if len(cases) != ref["uids"] or original["strata"]["all"]["positions"] != ref["positions"]:
        raise ValueError("Original denominator mismatch")
    print(json.dumps({"assigned": len(panel["rows"]), "valid": len(cases), "groups": len(groups),
          "archive_sha256": [hp, he], "baseline": original, "held_group_out": evaluate(cases, oof),
          "group_thresholds": Counter(str(THRESHOLDS[i]) for i in oof.values()),
          "full_fit_threshold": str(THRESHOLDS[full]),
          "fixed_rule_development": {str(t): evaluate(cases, dict.fromkeys(groups, i))
                                     for i, t in enumerate(THRESHOLDS)}}, indent=2))


if __name__ == "__main__":
    main()
