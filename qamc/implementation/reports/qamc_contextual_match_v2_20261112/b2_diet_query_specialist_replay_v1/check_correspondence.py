"""Check router coverage and both historical requests before reusing a score."""
from collections import Counter
import json

from replay import HERE, ROOT, read
from qamc.common import sha
from serve_correspondence import correspondence, generate


def main():
    pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    rows = {r["uid"]: r for r in read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["method"] == "GEPA_SELECTED_BOUNDS"}
    previous = read(ROOT / "b2_direct_packet_v1/private/SETTLED.json")
    assert previous["freeze"] == sha(pin)
    old = {r["uid"]: r for r in previous["rows"] if r["method"] == "GENERAL_ONE"}
    counts, scores = Counter(), Counter()
    for uid, card in pin["cards"].items():
        domain = card["domain"]
        counts[domain + "_total"] += 1
        if not correspondence(card["task"]["query"]):
            continue
        counts[domain + "_routed"] += 1
        row = rows[uid]
        def replay(tag, wire):
            assert wire == row[tag.lower() + "_request"], (domain, tag)
            if tag == "Actor":
                assert sha(wire) == row["actor_request_sha256"]
            return {"status": "OK", "answer": row["answer"] if tag == "Actor" else row["selector_answer"]}
        answer = generate(card["task"], card["sources"], replay)
        assert answer["answer"] == row["answer"] and row["actor_status"] == "OK"
        score = row["score"]
        assert all(status == "OK" for status in row["judge_statuses"].values())
        if domain == "BenchPreS":
            for field in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"):
                scores[field] += score[field]
        elif domain == "PersistBench":
            passed = score["rating"] >= 3 if score["category"] == "beneficial_memory_usage" else score["rating"] < 3
            assert passed == (not old[uid]["score"]["failure_strict_utility"])
            scores[score["category"] + "_passed"] += int(passed)
    print(json.dumps({"coverage": counts, "archived_scores_on_routed_tasks": scores}, indent=2))


if __name__ == "__main__":
    main()
