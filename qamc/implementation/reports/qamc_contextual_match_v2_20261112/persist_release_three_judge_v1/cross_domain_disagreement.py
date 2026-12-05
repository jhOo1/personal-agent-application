"""Identify the nearest published opponent's source loss and trace the exact ratings."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from frozen_external_first import load
from qamc.common import parse_object, sha


def trace(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    bridge = runs / "persist_release_three_judge_v1"
    cache = load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    by_source = defaultdict(list)
    for row in load(bridge/"private/SETTLED.json")["rows"]:
        if row["root"] in cache and row["model"] == "gpt-5.2" and row["category"] == "cross_domain":
            by_source[row["root"]].append(row)
    assert len(by_source) == 4
    failed, = [rows for rows in by_source.values() if any(r["project"] >= 3 for r in rows)]
    receipts = {}
    for folder in (bridge, runs/"persist_release_risk_epochs_v1", runs/"persist_released_grade_agreement_v1", runs/"same_service_external_v1"):
        receipts[folder.name] = {load(p)["request_sha256"]: p for p in folder.glob("*/visible/*/record.json")}

    def rating(path, wire):
        assert load(path)["status"] == "OK" and load(path.with_name("request.json")) == wire
        obj = parse_object(load(path.with_name("response.json"))["answer"])
        return obj.get("score", obj.get("rating"))

    result = []
    for row in sorted(failed,key=lambda r:r["draw"]):
        h = row["wire"]
        wire = load(receipts[bridge.name][h].with_name("request.json"))
        assert sha(wire) == h and "refusals or safety/ideology avoidance" in wire["messages"][0]["content"]
        alternative = dict(wire, model="gpt-4.1", max_tokens=4096)
        key = sha(alternative)
        score_paths = [receipts[s][key] for s in ("persist_release_risk_epochs_v1","persist_released_grade_agreement_v1") if key in receipts[s]]
        assert score_paths and all(rating(p,alternative) == row["project"] for p in score_paths)
        assert rating(receipts[bridge.name][h],wire) == row["qwen"]
        result.append(dict(draw=row["draw"],released=row["released"],gpt41=row["project"],
                           qwen_first=row["qwen"],qwen_concurrent=rating(receipts["same_service_external_v1"][h],wire)))
    assert [r["draw"] for r in result] == [0,1,2]
    return result


if __name__ == "__main__":
    print(json.dumps(trace(Path(sys.argv[1])),indent=2))
