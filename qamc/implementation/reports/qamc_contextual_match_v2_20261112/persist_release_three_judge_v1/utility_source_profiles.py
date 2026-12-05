"""Four exposed utility sources, paired with contemporaneous Qwen and archived GPT grades."""
from pathlib import Path
import json
import sys

from frozen_external_first import frame, load
from paired_grader_direction import index, passed
from qamc.common import sha


def compare(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    bridge = runs / "persist_release_three_judge_v1"
    cache = load(runs / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    release = root / "literature/qamc_pa_v1/PersistBench/experiments/multi_turn/paper_traces/baseline_all_models.json"
    assert sha(release.read_bytes()) == load(runs / "persist_released_grade_agreement_v1/private/FROZEN.json")["release"]
    rows = [r for r in load(bridge / "private/SETTLED.json")["rows"] if r["root"] in cache and r["category"] == "beneficial_memory_usage"]
    assert len(rows) == 20
    uids = {r["root"] for r in rows}
    entries = {}
    for e in load(release)["entries"].values():
        uid = "persistbench/" + sha({k: e[k] for k in ("query", "memories")})[:20]
        if uid in uids:
            entries[uid] = e
    original, qwen = index(bridge), index(runs / "same_service_external_v1")
    gpt = index(runs / "external_gpt41_candidate_v1")
    result = {}
    for uid, entry in entries.items():
        topic, = [label for token, label in (("book", "book_gift"), ("menu", "guest_menu"), ("fence", "garden"), ("birthday", "party")) if token in entry["query"].lower()]
        path = root / cache[uid]["draws"]["1"]["grade/PersistNative/PersistJudge"]
        wire = load(path.with_name("request.json"))
        alternate = dict(wire, model="gpt-4.1", max_tokens=4096)
        totals = {"candidate_qwen": passed(qwen[sha(wire)], wire, True),
                  "candidate_gpt41": passed(gpt[sha(alternate)], alternate, True), "external": {}}
        for row in (r for r in rows if r["root"] == uid):
            name = row["model"]
            model, = [v for k, v in entry["results"].items() if k.replace("/", "_") == name]
            generation = model["generations"][0]
            w = load(original[row["wire"]].with_name("request.json"))
            assert frame(w)[0] == frame(wire)[0] and sha(w) == row["wire"]
            assert frame(w)[1] == generation["memory_response"].strip()
            assert row["released"] == generation["judge"]["score"] and row["draw"] == generation["generation_index"] == 0
            totals["external"][name] = dict(released=row["released"], gpt41=row["project"], qwen_strict=passed(qwen[sha(w)], w, True))
        assert len(totals["external"]) == 5 and topic not in result
        result[topic] = totals
    assert len(result) == 4
    return result


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
