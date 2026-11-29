"""Inventory previously scored strong external answers under the same Figure 14 reconstruction."""
import argparse
from collections import Counter
import json
from pathlib import Path

import qualify as q

METHODS = ("RPR_PAPER_FULL", "MEMADAPTER_FULL", "DES2GEN_FULL")
ARCHIVES = (
    "rpe_generation_contract_crossover_v1",
    "rpe_figure14_grouped_bridge_v1",
    "rpeval_figure14_contract_v1",
    "rpeval_figure14_judge_v1",
    "rpe_generator_behavior_crossover_v1",
)


def inventory(asset):
    plan, refs, _, judge = q.links["prepare"](asset)
    assert len(refs) == 96
    archive = q.BASE / "rpeval_formal_multi_coverage_v1"
    exposed = {x["uid"] for x in q.read(archive/"PLAN.json")["cases"] if not x["independent_confirmation"]}
    assert refs.keys() <= exposed
    rows = [r for r in q.read(archive/"RESULT_ROWS.json") if r["uid"] in refs and r["method"] in METHODS]
    assert len(rows) == len({(r["uid"],r["method"]) for r in rows}) == len(refs)*len(METHODS)
    wires, keys = {}, {}
    by_method = {m: Counter() for m in METHODS}
    for r in rows:
        uid, method = r["uid"], r["method"]
        stratum = refs[uid]["stratum"]
        prefix = stratum + "/"
        counts = by_method[method]
        counts[prefix + "allocated"] += 1
        if r["actor_status"] != "OK" or not r["answer"]:
            counts[prefix + "no_completed_actor"] += 1
            continue
        wire = judge(uid, r["answer"], q.links["FIGURE"])
        digest = q.sha(wire)
        wires[digest] = wire
        keys[uid, method] = digest
    states = {}
    for name in ARCHIVES:
        for path in (q.RUNS/name).glob("*/visible/*/record.json"):
            record = q.read(path)
            digest = record["request_sha256"]
            if digest not in wires or record.get("reference_config_sha256") != plan["service_reference_sha256"]:
                continue
            assert q.read(path.with_name("request.json")) == wires[digest]
            state = record["status"]
            if state == "OK":
                reply = q.read(path.with_name("response.json"))["answer"]
                uid = next(u for (u, _), h in keys.items() if h == digest)
                match = q.links["score"]({"status": "OK", "answer": reply}, refs[uid]["positions"], q.links["FIGURE"])
                state = "valid_saved_grade" if match["status"] == "OK" else "invalid_saved_grade"
            if digest not in states or state == "valid_saved_grade":
                states[digest] = state
    for (uid, method), digest in keys.items():
        by_method[method][refs[uid]["stratum"] + "/" + states.get(digest, "not_found_in_scanned_archives")] += 1
    return dict(panel=96, source_groups=len({r["group"] for r in refs.values()}), logical=len(rows),
                eligible_answers=len(keys), unique_figure14_reconstruction_requests=len(wires),
                aggregate_by_method_and_stratum=by_method, archives=ARCHIVES, model_requests=0,
                scope="Partial exact receipt inventory. Missing means not found in the named archive directoriesand does not record dispatch.",
                scorer="Figure 14 reconstructed rubric with the project position addendum. Not released short scoring.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("appendix", type=Path)
    args = parser.parse_args()
    print(json.dumps(inventory(args.appendix.read_bytes()), indent=2, sort_keys=True))
