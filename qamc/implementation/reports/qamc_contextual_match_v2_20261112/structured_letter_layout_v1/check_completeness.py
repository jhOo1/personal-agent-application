"""Check input visibility and census every incomplete paired original-layout letter."""
import json
import sys
from collections import Counter
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def audit(repo):
    base = Path(__file__).resolve().parent.parent.name
    runs = repo / "runs" / base
    run = runs / "structured_letter_layout_v1/private"
    cards = read(runs / "common_writer_composition_v1/private/FROZEN.json")["cards"]
    rows = {(r["uid"], r["method"]): r for r in read(run / "SETTLED.json")["rows"]}
    gate = {r["uid"]: r for r in read(repo / "reports" / base / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["method"] == "GEPA_SELECTED_BOUNDS"}
    marks = Counter()
    for j in read(run / "BenchAttrs_MANIFEST.json")["units"]:
        uid = j["unit"]["root_id"]
        arm, metric = j["unit"]["method"].split("/")
        if metric != "BenchComplete":
            continue
        msgs = j["request"]["messages"]
        assert [m["role"] for m in msgs] == ["system", "user"]
        assert json.loads(msgs[1]["content"]) == {
            "task": cards[uid]["task"]["query"], "response": rows[uid, arm]["answer"]}
        marks[uid, arm] += 1
    assert len(marks) == 36 and all(v == 1 for v in marks.values())
    below = []
    for (uid, arm), row in rows.items():
        score = row["score"] or {}
        if arm == "ORIGINAL" and score.get("native_status") == "OK" and score["task_completeness"] < 5:
            assert cards[uid]["partition"] == "development"
            below.append((score["task_completeness"], gate[uid]["score"]["task_completeness"]))
    return {"completeness_requests_verified": sum(marks.values()),
            "original_complete_records": sum(r["method"] == "ORIGINAL" and
                                             (r["score"] or {}).get("native_status") == "OK"
                                             for r in rows.values()),
            "incomplete_original_and_gate_grade_pairs": sorted(below)}


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
