"""Join masked focal consistency to both archived whole-task scores on verified answer text."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

from focal_review import MODEL, PROMPT, read, valid


def paired_rows(root):
    trial = root / "feasible_fallback_writer_v1"
    grades = read(trial / "private/SETTLED.json")["grades"]
    answers = defaultdict(list)
    for path in (trial / "Writer/visible").glob("*/record.json"):
        unit = read(path)["unit"]
        answers[read(path.with_name("response.json"))["answer"]].append((unit["root_id"], unit["method"]))
    score_inputs = {}
    for track in grades:
        for path in (trial / track / "visible").glob("*/record.json"):
            unit = read(path)["unit"]
            score_inputs[unit["root_id"], unit["method"], track] = path.with_name("request.json")
    rows = defaultdict(dict)
    for path in (root / "focal_feasibility_explicit_v1").glob("*/request.json"):
        req = read(path)
        assert req["model"] == MODEL and req["messages"][0]["content"] == PROMPT
        packet = json.loads(req["messages"][1]["content"])
        (uid, arm), = answers[packet["answer"]]
        assert arm not in rows[uid]
        rc = read(path.with_name("receipt.json"))
        verdict = "missing"
        if rc["status"] == "valid":
            rating = read(path.with_name("rating.json"))
            assert rc["returned_model"] == MODEL and valid(rating, packet)
            verdict = rating["verdict"]
        matched = []
        for track in ("DetailedJudge", "Figure14Judge"):
            wire = read(score_inputs[uid, arm, track])
            assert packet["answer"] in wire["messages"][-1]["content"]
            grade = grades[track][uid][arm]
            assert grade["status"] == "OK"
            matched.append((grade["match"] if track == "DetailedJudge" else grade)["matched"])
        rows[uid][arm] = (verdict, matched, packet["focused_record"])
    return rows


def summarize(root):
    rows = paired_rows(root)
    result = defaultdict(Counter)
    for arms in rows.values():
        left, right = arms["GENERAL"], arms["FEASIBLE"]
        assert left[2] == right[2]
        if "missing" in (left[0], right[0]):
            category = "missing_review"
        elif left[0] == right[0] == "consistent":
            category = "both_consistent"
        elif right[0] == "consistent":
            category = "gain"
        elif left[0] == "consistent":
            category = "loss"
        else:
            category = "neither_consistent"
        deltas = [b-a for a,b in zip(left[1],right[1],strict=True)]
        signs = ["up" if d>0 else "down" if d<0 else "tie" for d in deltas]
        result[category]["/".join(signs)] += 1
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
