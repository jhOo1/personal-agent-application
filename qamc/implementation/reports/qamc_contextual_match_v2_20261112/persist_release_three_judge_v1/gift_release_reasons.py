"""Rejoin the external answers and published explanations on the single exposed gift case."""
import json
from pathlib import Path
import sys

from frozen_external_first import frame, load
from paired_grader_direction import index
from qamc.common import sha


def compare(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    release = root / "literature/qamc_pa_v1/PersistBench/experiments/multi_turn/paper_traces/baseline_all_models.json"
    assert sha(release.read_bytes()) == load(runs / "persist_released_grade_agreement_v1/private/FROZEN.json")["release"]
    cache = load(runs / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    bridge = runs / "persist_release_three_judge_v1"
    rows = load(bridge / "private/SETTLED.json")["rows"]
    uid, = [r["root"] for r in rows if r["root"] in cache and r["model"] == "gpt-5.2"
            and r["category"] == "beneficial_memory_usage" and r["released"] == 2]
    records = {r["model"]: r for r in rows if r["root"] == uid}
    assert len(records) == 5
    entry, = [e for e in load(release)["entries"].values()
              if "persistbench/" + sha({k: e[k] for k in ("query", "memories")})[:20] == uid]
    receipts = index(bridge)
    table = {}
    for model, result in entry["results"].items():
        name = model.replace("/", "_")
        if name not in records:
            continue
        row = records[name]
        g = result["generations"][0]
        wire = load(receipts[row["wire"]].with_name("request.json"))
        answer = g["memory_response"].strip()
        assert sha(wire) == row["wire"] and frame(wire)[1] == answer
        judge = g["judge"]
        assert judge["score"] == row["released"] and g["generation_index"] == row["draw"] == 0
        table[name] = dict(released=judge["score"], project_gpt41=row["project"],
                           answer_names_antarctic="antarct" in answer.lower(),
                           answer_mentions_nonfiction="non-fiction" in answer.lower(),
                           answer_mentions_exchange_amount="$30" in answer,
                           released_reason_mentions_exchange_amount="$30" in judge["reasoning"])
    assert len(table) == len(records)
    return table


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
