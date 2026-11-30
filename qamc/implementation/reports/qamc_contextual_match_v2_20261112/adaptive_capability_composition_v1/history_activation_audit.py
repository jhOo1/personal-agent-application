"""Audit fixed exposure against author labels and bound the value of routing among saved answers."""

import argparse
from collections import Counter, defaultdict
import json

from capability_trial import ARMS, HERE, PRIVATE, metrics
from summarize_reassembly import aligned


def read(path):
    return json.loads(path.read_bytes())


def visibility(cards, decisions, parent):
    labels = {row["uid"]: row for row in parent["rows"]}
    table = defaultdict(Counter)
    vanished = Counter()
    for case in cards:
        uid = case["uid"]
        if case["domain"] != "RPEval":
            continue
        ids = [source["memory_id"] for source in case["sources"]]
        vote = labels[uid]
        decision = decisions[uid]
        proposed = decision["proposals"]
        static = ({i for ids in proposed.values() for i in ids} if proposed is not None else set(ids))
        adaptive = ({i for lane in decision["active"] for i in proposed[lane]}
                    if proposed is not None and decision["route_status"] == "OK" else static)
        for source, label in zip(ids, vote["labels"], strict=True):
            table["available"][label] += 1
            table["static"][label] += source in static
            table["adaptive"][label] += source in adaptive
            table["ipe_c"][label] += vote["old_route"] == "REUSE_RP"
            vanished[label] += source in static and source not in adaptive
            for lane, entries in (proposed or {}).items():
                table[lane][label] += source in entries
    return {"selected_positions": dict(table), "removed_by_adaptive": dict(vanished)}


def headroom(plan, result):
    by_key = {(row["uid"], row["method"]): row for row in result["rows"]}
    fixed = defaultdict(Counter)
    for case in plan["rows"]:
        uid, benchmark = case["uid"], case["domain"]
        refs = ("SPECIALIST", *ARMS)
        raw = {arm: by_key[uid, arm] for arm in ARMS}
        values = {arm: metrics(case, row["score"]) for arm, row in raw.items()}
        values["SPECIALIST"] = metrics(case, case["base_score"])
        # Common coverage makes every endpoint compete on exactly the same cases.
        for key in (benchmark, benchmark + "/" + case["stratum"]):
            summary = fixed[key]
            summary["assigned"] += 1
            if not aligned(values, refs):
                continue
            summary["common"] += 1
            summary["positions"] += values["SPECIALIST"]["positions"]
            for arm in refs:
                summary[arm] += values[arm]["primary"]
            summary["posthoc_max"] += max(values[arm]["primary"] for arm in ARMS)
            summary["routes_with_relative_headroom"] += any(
                values[arm]["primary"] > values["ADAPTIVE"]["primary"] for arm in ARMS)
            summary["routes_that_cannot_match_specialist"] += (
                max(values[arm]["primary"] for arm in ARMS) < values["SPECIALIST"]["primary"])
            summary["same_wire_static_adaptive"] += (
                raw["STATIC"]["actor_request_sha256"] == raw["ADAPTIVE"]["actor_request_sha256"])
    return dict(fixed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rpe-interim", action="store_true")
    args = parser.parse_args()
    if args.rpe_interim:
        from rpe_partial_replay import read_partial

        plan, result = read_partial()
    else:
        plan = read(PRIVATE / "FROZEN.json")
        result = read(PRIVATE / "RESULTS.json")
    labels = read(HERE.parent / "ipe_c_two_endpoint_completion_v1" / "RESULTS.json")
    print(json.dumps({"rpe_visibility": visibility(plan["rows"], result["decisions"], labels),
                      "posthoc_answer_capacity": headroom(plan, result), "model_requests": 0},
                     indent=2, sort_keys=True))
