"""Bind the exposed sleep-task diagnostic to deployed wires and corrected grades."""
import hashlib
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def trace(root, wires):
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    grades_root = root / "qamc_p_fixed_writer_qwen_grading_v1"
    grades = read(grades_root / "private/SETTLED.json")["grades"]
    prefix = "rpeval/formal_multi_v1/implicit/"
    assert cards[prefix+"024"]["task"] == cards[prefix+"082"]["task"]
    assert cards[prefix+"029"]["task"] != cards[prefix+"082"]["task"]
    output = {}
    for suffix in ("029", "082", "024"):
        uid = prefix + suffix
        wire = wires[uid]
        body = wire["messages"][1]["content"]
        if body.startswith("{"):
            visible = [s["memory_id"] for s in json.loads(body)["history"]]
        else:
            assert "<Personas>\n[]\n" in body and "<Intents>\nNone" in body
            visible = []
        row = {"deployed_visible": visible, "paired": {}}
        for track in ("DetailedJudge", "Figure14Judge"):
            cells = grades[track].get(uid, {})
            for arm in ("KEEP", "EMPTY"):
                if arm not in cells:
                    continue
                result = cells[arm]
                assert result["status"] == "OK"
                matches = []
                for path in grades_root.glob(track+"*/visible/*/record.json"):
                    rec = read(path)
                    unit = rec["unit"]
                    if (unit["root_id"], unit["method"]) == (uid, arm):
                        response = read(path.with_name("response.json"))
                        assert response["model"] == "qwen3.8-flash"
                        matches.append({"request_sha256": rec["request_sha256"],
                                        "grade_sha256": hashlib.sha256(response["answer"].encode()).hexdigest()})
                assert len(matches) == 1
                score = result.get("match", result)
                row["paired"].setdefault(arm, {})[track] = dict(matches[0], matched=score["matched"], positions=score["positions"])
        output[suffix] = row
    return output


if __name__ == "__main__":
    print(json.dumps(trace(Path(sys.argv[1]), read(Path(sys.argv[2]))), indent=2))
