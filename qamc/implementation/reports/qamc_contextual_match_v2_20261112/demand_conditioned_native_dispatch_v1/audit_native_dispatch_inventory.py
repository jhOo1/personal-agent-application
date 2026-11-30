"""Audit assignment coverage, archive provenance, and fixed-contract headroom offline."""

from collections import Counter, defaultdict
import json
from statistics import median

from dispatch_policy import CONTRACTS, pack_totals
import trial_dispatch as trial

DISPUTED_RPE = {
    "rpeval/official_dev_v2/explicit_preference/multi/108",
    "rpeval/formal_multi_v1/implicit/043",
}


def audit():
    plan = trial.READ(trial.PRIVATE / "FROZEN.json")
    result = trial.READ(trial.PRIVATE / "RESULTS.json")
    endpoints = {(r["uid"], r["method"]): r for r in result["rows"]}
    if set(endpoints) != {(uid, arm) for uid in plan["cards"] for arm in CONTRACTS}:
        raise ValueError("native endpoint matrix differs from frozen assignment")
    coverage = defaultdict(Counter)
    dispositions = defaultdict(Counter)
    oracle_margin = {}
    mapping = defaultdict(Counter)
    query_forms = defaultdict(Counter)
    all_methods = (*CONTRACTS, "DND", "GENERIC", "SHAPE")
    for uid, item in plan["cards"].items():
        card = item["card"]
        domain = card["domain"]
        tag = result["demand"]["tags"].get(uid, "INVALID_OR_MISSING")
        query = card["task"]["query"]
        form = "contains_han" if any("\u4e00" <= character <= "\u9fff" for character in query) else "no_han"
        query_forms[domain][form] += 1
        cuts = (domain, f'{domain}/{card["stratum"]}')
        scores = {}
        for name in CONTRACTS:
            row = endpoints[uid, name]
            provenance = row["actor_origin"] or "NO_ACTOR_ORIGIN"
            dispositions[domain][f'{name}/{provenance}/{row["actor_status"]}'] += 1
            scores[name] = row
        for cut in cuts:
            mapping[cut][tag] += 1
            for metric in ("score", "qwen_score") if domain == "PersistBench" else ("score",):
                key = f"{cut}/{metric}"
                coverage[key]["assigned"] += 1
                for m in all_methods:
                    chosen = m if m in CONTRACTS else result["picks"][uid][m]
                    coverage[key][f"{m}/FIGURE17_chosen"] += chosen == "FIGURE17"
                    coverage[key][f"{m}/GEPA_chosen"] += chosen == "GEPA"
                    if trial.delivery.parent.metrics(card, scores[chosen][metric]) is not None:
                        coverage[key][f"{m}/valid"] += 1
    summary = trial.summarize(plan, result)["summary"]
    for cut, values in summary.items():
        for domain, group in values["groups"].items():
            fixed = {m: values["metrics"][m][domain]["primary"] for m in CONTRACTS}
            best = max(fixed.values())
            oracle_margin[f"{cut}/{domain}"] = {"common": group["common"],
                                               "paired_fixed_primary": fixed,
                                               "oracle_minus_best_fixed": group["oracle_primary"] - best}
    elapsed = defaultdict(list)
    for row in result["ledger"]:
        if isinstance(row.get("elapsed_seconds"), (int, float)):
            elapsed[row["unit"]["stage"]].append(row["elapsed_seconds"])
    latency = {stage: {"observed": len(values), "median_s": round(median(values), 3),
                       "max_s": round(max(values), 3)} for stage, values in elapsed.items()}
    rpe = [c for c in trial.cells_for(plan, result["rows"]) if c["domain"] == "RPEval"]
    without_disputes = [c for c in rpe if c["uid"] not in DISPUTED_RPE]
    # These two explanations were inspected after scoring. Keep this as an
    # explicitly separate sensitivity cut, with every raw score unchanged.
    descriptive = {"excluded": len(rpe) - len(without_disputes),
                   "common": len(without_disputes),
                   "metrics": {a: pack_totals(without_disputes, lambda c, arm=a:
                                            arm if arm in CONTRACTS else result["picks"][c["uid"]][arm])["RPEval"]
                               for a in all_methods}}
    return {"coverage": coverage, "endpoint_dispositions": dispositions, "oracle_margin": oracle_margin,
            "elapsed_by_stage": latency,
            "rpe_descriptive_dispute_sensitivity": descriptive,
            "query_script_proxy_by_benchmark": query_forms,
            "demand_by_benchmark_and_stratum": mapping, "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
