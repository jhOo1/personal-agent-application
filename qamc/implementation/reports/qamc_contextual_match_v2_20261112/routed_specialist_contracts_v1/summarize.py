"""Compare each independent expert arm to its actual joint-Proposer control."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
NEW = ROOT / HERE.name
PARENT = ROOT / "shared_task_expert_v1"
BASE = run_path(str(HERE.parent / "shared_task_expert_v1/summarize.py"))
PAIRS = (("INDEPENDENT_TASK_ROUTE", BASE["B1"]),
         ("INDEPENDENT_MEMORY_ROUTE", BASE["B2"]),
         ("INDEPENDENT_TASK_ROUTE", BASE["A"]),
         ("INDEPENDENT_MEMORY_ROUTE", BASE["A"]),
         ("INDEPENDENT_MEMORY_ROUTE", "INDEPENDENT_TASK_ROUTE"))
STAGES = ("RoutedSpecialist", "RoutedActor", "RPEvalJudge", "BenchAttrs", "PersistNative")


def read(path):
    return json.loads(path.read_bytes())


def stats(cases, rows):
    result = {}
    for current, control in PAIRS:
        paired = Counter()
        a_sum, b_sum, shifts = Counter(), Counter(), Counter()
        for case in cases:
            uid = case["uid"]
            left, right = rows[uid, current], rows[uid, control]
            if any(row["benchmark"] != case["domain"] or row["group"] != case["group"]
                   for row in (left, right)):
                raise ValueError("Method source binding changed")
            shifts["source_changed"] += left["visible_ids"] != right["visible_ids"]
            if left["actor_status"] == right["actor_status"] == "OK":
                shifts["outputs_available"] += 1
                shifts["answer_changed"] += left["answer_sha256"] != right["answer_sha256"]
            a, b = BASE["metrics"](left), BASE["metrics"](right)
            if a is None or b is None:
                continue
            BASE["check_denominators"]((a, b))
            a_sum.update(a)
            b_sum.update(b)
            delta = a["primary"] - b["primary"]
            paired.update({"win" if delta > 0 else "loss" if delta < 0 else "tie": 1})
        result[f"{current}_vs_{control}"] = {"assigned": len(cases), "paired": sum(paired.values()),
                                            "candidate": a_sum, "control": b_sum, "outcomes": paired,
                                            "input_output_changes": shifts}
    return result


def main():
    independent = read(NEW / "private/SETTLED.json")
    joint = read(PARENT / "private/SETTLED.json")
    cards = read(NEW / "private/FROZEN.json")["cards"]
    refs = {(r["uid"], r["method"]): r for r in independent["rows"] + joint["rows"]}
    if len(cards) != 26 or len(refs) != 130:
        raise ValueError("Expected the full frozen five-arm aggregation")
    scopes = defaultdict(list)
    for r in cards:
        scopes[r["domain"]].append(r)
        scopes[f'{r["domain"]}/{r["stratum"]}'].append(r)
    traces = read(NEW / "private/TRACES.json")
    predicted_lanes, failed_lanes = Counter(), Counter()
    for record in traces.values():
        predicted_lanes.update(record["lanes"].keys())
        failed_lanes.update(lane for lane, state in record["lanes"].items() if state != "OK")
    entries = {s: [read(f) for f in (NEW / s / "visible").glob("*/record.json")] for s in STAGES}
    cost = {s: dict(physical=len(records), states=Counter(r["status"] for r in records),
                    tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in records),
                    unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in records))
            for s, records in entries.items()}
    print(json.dumps({"panels": {k: stats(c, refs) for k, c in scopes.items()},
                      "logical_lane_trials": predicted_lanes, "logical_lane_failures": failed_lanes,
                      "cost": cost, "dispatch": independent["dispatch"]}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
