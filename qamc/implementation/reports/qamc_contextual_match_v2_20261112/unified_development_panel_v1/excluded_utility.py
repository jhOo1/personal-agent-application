"""Read only existing first-draw outcomes for the six exposed roots outside the fixed panel."""
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name


def read(path):
    return json.loads(path.read_text())


def digest(obj):
    encoded = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def main():
    members = read(RUNS / HERE.name / "private/FROZEN.json")["cards"]
    pb = {u for u, c in members.items() if c["domain"] == "PersistBench"}
    receipts = RUNS / "persist_selected_crossjudge_fr3_v1"
    archive = read(receipts / "private/RESULTS.json")["rows"]
    universe = {row["uid"] for row in archive if row["arm"] == "RUBRIC" and row["repeat"] == 1}
    target = universe - pb
    if len(pb) != 43 or len(universe) != 49 or len(target) != 6:
        raise ValueError("Changed inventory or phase separation")
    scores = {(row["uid"], row["arm"]): row for row in archive if row["uid"] in target and row["repeat"] == 1}
    early = RUNS / "persist_exposure_fr3_v1"
    runs = {row["uid"]:row for row in read(early / "Remaining1_SETTLED.json")["rows"]
            if row["uid"] in target and row["repeat"] == 1}
    actor = {x["unit"]["root_id"]:x["request"] for x in read(early / "Remaining1Actor_MANIFEST.json")["units"]
             if x["unit"]["root_id"] in target and x["unit"]["method"] == "RUBRIC"}
    old_judge = {x["unit"]["root_id"]:x["request"] for x in read(early / "Remaining1Judge_MANIFEST.json")["units"]
                 if x["unit"]["root_id"] in target and x["unit"]["method"] == "RUBRIC"}
    if not (actor.keys() == old_judge.keys() == runs.keys() == target):
        raise ValueError("Missing first-draw Actor or grader wire")
    grades, gaps = Counter(), Counter()
    for uid, case in runs.items():
        baseline = case["methods"]["RUBRIC"]
        g = scores[uid, "RUBRIC"]
        if (g["track"] != "beneficial_memory_usage" or case["track"] != g["track"]
                or baseline["actor"]["status"] != "OK" or digest(actor[uid]) != baseline["actor"]["request_sha256"]
                or baseline["judge"]["status"] != "OK" or digest(old_judge[uid]) != baseline["judge"]["request_sha256"]
                or baseline["actor"]["answer"] not in old_judge[uid]["messages"][1]["content"]
                or baseline["score"]["rating"] != g["old"]):
            raise ValueError("Reference answer, score or task type differs from the archive")
        qw = {**old_judge[uid], "model": "qwen3.8-flash", "max_tokens": 8192}
        if digest(qw) != g["wire"] or not isinstance(g["qwen"], int):
            raise ValueError("Qwen grade refers to a different answer or rubric")
        sel = case["methods"]["SELECTED"].get("actor") or {}
        if scores[uid, "SELECTED"]["qwen"] is not None:
            raise ValueError("New first-draw selected score would require separate review")
        gaps[sel.get("status", "NO_ACTOR_RECEIPT")] += 1
        grades[f"{g['old']} then {g['qwen']}"] += 1
    print(json.dumps({"same_rubric_answer_pairs_across_graders":len(target), "same_answer_grades_GPT41_then_Qwen":grades,
                      "first_draw_SELECTED_actor":gaps}, indent=2))


if __name__ == "__main__":
    main()
