"""Compare only preselected, exact-wire replacements with usable saved grades."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
GENERAL = ROOT / "generalist_compute_control_v1"
INDEPENDENT = ROOT / "routed_specialist_contracts_v1"
METRICS = run_path(str(HERE.parent / "shared_task_expert_v1/summarize.py"))


def read(path):
    return json.loads(path.read_bytes())


def index():
    measurements = defaultdict(dict)
    for base in (GENERAL, INDEPENDENT):
        for row in read(base / "private/SETTLED.json")["rows"]:
            if row["actor_status"] != "OK" or sha(row["answer"]) != row["answer_sha256"]:
                continue
            key = (row["uid"], row["actor_request_sha256"])
            value = METRICS["metrics"](row)
            measurements[key][sha([value, row["answer_sha256"]])] = (value, row)
    return measurements


def tally(saved, plan):
    counts = defaultdict(Counter)
    support = defaultdict(Counter)
    paired = []
    used = set()
    for w in plan:
        if not w["exact_answer_already_available"]:
            continue
        uid, lane = w["uid"], w["lane"]
        origin, intervention = (w["first_actor_sha256"], w["single_lane_actor_sha256"])
        key = (uid, lane, origin, intervention)
        if key in used:
            raise ValueError("Duplicate intervention identity")
        used.add(key)
        before, after = saved.get((uid, origin), {}), saved.get((uid, intervention), {})
        if len(before) != 1 or len(after) != 1:
            counts[lane]["missing_or_ambiguous_paired_score"] += 1
            continue
        (before_metrics, old), = before.values()
        (after_metrics, new), = after.values()
        if before_metrics is None or after_metrics is None:
            counts[lane]["missing_or_ambiguous_paired_score"] += 1
            continue
        METRICS["check_denominators"]((before_metrics, after_metrics))
        if old["benchmark"] != new["benchmark"] or old["stratum"] != new["stratum"]:
            raise ValueError("Saved grade pair belongs to different benchmark slices")
        delta = after_metrics["primary"] - before_metrics["primary"]
        outcomes = (lane, old["benchmark"], f'{old["benchmark"]}/{lane}')
        for label in outcomes:
            counts[label]["paired"] += 1
            counts[label]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
        for label in outcomes[1:]:
            support[label].update({k: v - before_metrics[k] for k, v in after_metrics.items()})
        paired.append({"uid": uid, "lane": lane, "method_from": old["method"], "method_to": new["method"],
                       "benchmark": new["benchmark"], "source_added": w["source_added"],
                       "source_removed": w["source_removed"], "before": before_metrics, "after": after_metrics,
                       "answer_same_text": old["answer_sha256"] == new["answer_sha256"]})
    return counts, support, paired


def main():
    path = ROOT / HERE.name / "private"
    plan = read(path / "WIRES.json")
    counts, deltas, paired = tally(index(), plan)
    output = path / "SCORED_WIRES.json"
    try:
        with output.open("x") as handle:
            json.dump(paired, handle, indent=2)
    except FileExistsError:
        if read(output) != paired:
            raise ValueError("Saved comparison differs from exact-wire replay") from None
    print(json.dumps({"coverage": counts, "summed_metric_deltas": deltas,
                      "frozen_score_blind_plan_sha256": sha(plan),
                      "eligible_exact_actor_pairs": sum(w["exact_answer_already_available"] for w in plan),
                      "fully_scored_pairs": len(paired)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
