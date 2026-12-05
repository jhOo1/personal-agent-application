"""Link source-focused masked verdicts and whole-task grades for identical deliveries."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

from support_review import MODEL, PROMPT, prepare, read, valid


def replay(root, public_rows=False):
    ordinary = root / "feasible_fallback_writer_v1"
    construction = root / "self_contained_option_writer_v1"
    uids = {}
    for p in (construction / "Writer/visible").glob("*/record.json"):
        answer = read(p.with_name("response.json"))["answer"]
        assert answer not in uids
        uids[answer] = read(p)["unit"]["root_id"]
    grades = [read(folder / "private/SETTLED.json")["grades"] for folder in (ordinary, construction)]
    table = defaultdict(Counter)
    rows = []
    for n, pair, arms in prepare(root):
        arm_map = dict(zip(("X", "Y"), arms))
        uid = uids[pair["X" if arms[0] == "CONSTRUCT" else "Y"]]
        directory = root / "support_action_review_v1" / str(n)
        wire = read(directory / "request.json")
        receipt = read(directory / "receipt.json")
        assert receipt["status"] == "valid" and receipt["returned_model"] == MODEL
        assert wire["messages"][0]["content"] == PROMPT
        assert json.loads(wire["messages"][1]["content"]) == json.loads(json.dumps(pair))
        rating = read(directory / "rating.json")
        assert valid(rating, pair)
        def votes(indices):
            return [arm_map.get(i["winner"], i["winner"]) for i in rating["items"] if i["id"] in indices]
        b, c = votes(pair["focus"]), votes(pair["protect"])
        row_counts = {"B": dict(Counter(b)), "C": dict(Counter(c)), "positions": len(pair["history"])}
        subsets = ["all"]
        if c and set(c) == {"CONSTRUCT"}:
            subsets.append("all_C_favor_construct")
            if set(b) == {"GENERAL"}:
                subsets.append("all_C_construct_all_B_general")
        for track in ("DetailedJudge", "Figure14Judge"):
            scores = []
            for data, arm in zip(grades, ("GENERAL", "CONSTRUCT")):
                grade = data[track][uid][arm]
                assert grade["status"] == "OK"
                value = grade.get("match", grade)
                assert value["positions"] == len(pair["history"])
                scores.append(value["matched"])
            row_counts[track] = scores
            diff = scores[1] - scores[0]
            for subset in subsets:
                row = table[subset + "/" + track]
                row.update(tasks=1, positions=len(pair["history"]), general=scores[0], construct=scores[1])
                row["win" if diff > 0 else "loss" if diff < 0 else "tie"] += 1
        rows.append(row_counts)
    if public_rows:
        return sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))
    return table


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]), public_rows=sys.argv[2:] == ["--public-rows"]), indent=2, sort_keys=True))
