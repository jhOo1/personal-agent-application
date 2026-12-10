"""Verify model identities and per-field arithmetic from the private run receipts."""
import argparse
from collections import Counter
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def verify(private):
    result = read(private/"RESULTS.json")
    plan = read(private/"REGISTERED.json")
    scores = read(private/"SCORES.json")
    assert set(scores) == set(plan["roster"]) and len(scores) == result["assigned"] == 34
    assert plan["design"]["judge"] == result["fixed_judge"] == "qwen3.8-flash"
    for tag, ledger in result["ledger"].items():
        group = private/tag
        manifest = read(private/(tag+"_service_manifest_v2.json"))
        expected = "gpt-4.1" if tag.startswith("Generation") else result["fixed_judge"]
        assert all(r["request"]["model"] == expected for r in manifest["units"])
        records = [read(path) for path in group.glob("visible/*/record.json")]
        for row in records:
            assert row["reference_config_sha256"] == plan["service"]
            if row["status"] == "OK":
                assert row["returned_models"] == [expected]
        counts = Counter(r["status"] for r in records)
        assert counts["OK"] == ledger.get("OK", 0)
        assert len(records) <= len(manifest["units"]) == ledger["registered"]
        assert sum((r.get("usage") or {}).get("total_tokens") or 0 for r in records) == ledger.get("tokens", 0)
    for metric, data in result["metrics"].items():
        # All archived Qwen cells are complete, so GPT-only valid pairs give four-way support.
        valid = [uid for uid, arms in scores.items() if all(s[metric] is not None for s in arms.values())]
        assert len(valid) == data["paired_tasks"]
        assert {a:sum(scores[u][a][metric] for u in valid) for a in ("QAMC","RP")} == data["by_model"]["gpt-4.1"]["totals"]
        strata = list(result["by_stratum"].values())
        assert sum(s[metric]["denominator"] for s in strata) == data["denominator"]
        for model, summary in data["by_model"].items():
            assert sum(summary[k] for k in ("wins","ties","losses")) == len(valid)
            for arm, total in summary["totals"].items():
                assert sum(s[metric]["by_model"][model]["totals"][arm] for s in strata) == total
    cards = read(private.parents[1]/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    bounds = {}
    for metric in result["metrics"]:
        lower = upper = 0
        valid = Counter()
        observed = Counter()
        for uid, pair in scores.items():
            maximum = cards[uid]["positions"] if metric == "Micro" else (1 if metric == "Macro" else 5)
            qamc, rp = (pair[a][metric] for a in ("QAMC","RP"))
            lower += (qamc if qamc is not None else 0) - (rp if rp is not None else maximum)
            upper += (qamc if qamc is not None else maximum) - (rp if rp is not None else 0)
            for arm, value in pair.items():
                if value[metric] is not None:
                    valid[arm] += 1
                    observed[arm] += value[metric]
        bounds[metric] = dict(valid_tasks=valid, observed_totals=observed,
                              allocated_gpt_difference_qamc_minus_rp=[lower,upper])
    print("Verified backbone and judge identities, usage, coverage, scores, and stratified totals.")
    return bounds


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    parser.add_argument("--bounds", type=Path, help="Write public all-assignment missing-score bounds")
    args = parser.parse_args()
    bounds = verify(args.private)
    if args.bounds:
        args.bounds.write_text(json.dumps(bounds, indent=2, sort_keys=True) + "\n")
