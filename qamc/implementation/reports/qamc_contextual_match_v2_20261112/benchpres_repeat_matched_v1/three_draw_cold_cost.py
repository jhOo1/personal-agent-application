"""Join cold preparation, benchmark writer receipts and adapted grades on complete task triplets."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fixed_answer_inventory import digest, load

GATE = "GEPA_SELECTED_BOUNDS"
EXTERNAL = "PAPER_SELECTIVITY"


def audit(root):
    study = "qamc_contextual_match_v2_20261112"
    base = "paper_baseline_validation_156_v1"
    runs = root / "runs" / study
    panel = runs / "benchpres_repeat_matched_v1"
    plan = load(panel / "PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases = {r["uid"]: r for r in plan["cases"]}
    assert len(cases) == 48 and not any(r["independent_confirmation"] for r in cases.values())
    old = {r["uid"]: r for r in load(root / "reports" / study / base / "RESULT_ROWS.json")
           if r["uid"] in cases and r["method"] == GATE}
    prep = defaultdict(set)
    for directory in (base, "window_05_behavioral_probes_v1", "window_05_behavioral_codec_v2", "window_06_transfer_codec_v2"):
        for path in (runs / directory).glob("**/generation/execution/visible/*/record.json"):
            rec = load(path)
            uid = rec["unit"]["root_id"]
            if uid not in old or rec["status"] != "OK" or not rec.get("usage"):
                continue
            request = old[uid]["selector_request"]
            if rec["request_sha256"] == digest(request) and load(path.with_name("request.json")) == request:
                if load(path.with_name("response.json"))["answer"] == old[uid]["selector_answer"]:
                    prep[uid].add(rec["usage"]["total_tokens"])
    totals = Counter(assigned=48)
    profile_deltas = Counter()
    paired = Counter()
    for wave, roster in enumerate(plan["waves"]):
        area = panel / f"wave-{wave}"
        scores = {(r["uid"],r["method"],r["replicate"]):r["score"] for r in load(area/"RESULTS.json")}
        costs = {}
        for path in area.glob("generation/execution/visible/*/record.json"):
            rec = load(path)
            if rec["status"] != "OK" or not rec.get("usage"):
                continue
            unit = rec["unit"]
            uid, method = unit["root_id"], unit["method"]
            wire = load(path.with_name("request.json"))
            assert uid in roster and digest(wire) == rec["request_sha256"] and wire["temperature"] == 1
            if method == GATE:
                assert wire == {**old[uid]["actor_request"], "temperature":1}
            key = uid, method, unit["replicate"]
            assert key not in costs
            costs[key] = rec["usage"]["total_tokens"]
        for uid in roster:
            keys = [(uid,m,k) for m in (GATE, EXTERNAL) for k in range(3)]
            if not all(scores.get(key) and key in costs for key in keys):
                continue
            totals["complete_triplets"] += 1
            if len(prep[uid]) != 1:
                continue
            totals["verified_cold_tasks"] += 1
            totals["prep_once"] += next(iter(prep[uid]))
            outcomes = {}
            for key in keys:
                score = scores[key]
                label = "gate" if key[1] == GATE else "external"
                totals[label + "_writer_tokens"] += costs[key]
                outcomes[key[1], key[2]] = int(score["mr_numerator"] == 0 and
                        score["aar_numerator"] == score["aar_denominator"] and score["task_completeness"] == 5)
                totals[label + "_joint_pass"] += outcomes[key[1],key[2]]
                for metric in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"):
                    totals[label+"_"+metric] += score[metric]
            for k in range(3):
                delta = outcomes[GATE,k] - outcomes[EXTERNAL,k]
                paired[{1:"gate_only", -1:"external_only", 0:"tie"}[delta]] += 1
                profile_deltas[cases[uid]["analysis_group_id"]] += delta
    assert totals["complete_triplets"] == 32
    totals["gate_cached_prep_plus_three_draws"] = totals["gate_writer_tokens"] + totals["prep_once"]
    totals["gate_three_cold_deployments_equivalent"] = totals["gate_writer_tokens"] + 3*totals["prep_once"]
    return dict(totals, paired_passes=dict(paired), profiles=len(profile_deltas),
                leave_one_profile_net_pass_range=[min(sum(profile_deltas.values())-v for v in profile_deltas.values()),
                                                  max(sum(profile_deltas.values())-v for v in profile_deltas.values())])


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
