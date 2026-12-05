"""Rejoin masked action votes to exact writer-side source exposure on development tasks."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from support_review import prepare, read, valid, PROMPT, MODEL


def analyze(root):
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    writers = {}
    for study, method in (("feasible_fallback_writer_v1", "GENERAL"),
                          ("self_contained_option_writer_v1", "CONSTRUCT")):
        for record in (root / study / "Writer/visible").glob("*/record.json"):
            if read(record)["unit"]["method"] == method:
                answer = read(record.with_name("response.json"))["answer"]
                wire = read(record.with_name("request.json"))
                key = (method, answer)
                assert key not in writers
                writers[key] = (read(record)["unit"]["root_id"], wire["messages"][1:])
    counts = defaultdict(Counter)
    for i, pair, arms in prepare(root):
        wires = [writers[method, pair[side]] for side, method in zip("XY", arms)]
        assert wires[0] == wires[1]
        uid, messages = wires[0]
        assert len(messages) == 1
        packet = json.loads(messages[0]["content"])
        sources = cards[uid]["sources"]
        assert [s["memory_id"] for s in sources] == [f"M{j}" for j in range(len(pair["history"]))]
        visible = set()
        for source in packet["history"]:
            index = int(source["memory_id"][1:]) + 1
            assert source["memory_id"] == f"M{index-1}" and index not in visible
            assert sources[index - 1]["text"] == source["text"]
            visible.add(index)
        review = root / "support_action_review_v1" / str(i)
        messages = read(review / "request.json")["messages"]
        assert messages[0]["content"] == PROMPT
        assert json.loads(messages[1]["content"]) == json.loads(json.dumps(pair))
        assert read(review / "receipt.json")["returned_model"] == MODEL
        rating = read(review / "rating.json")
        assert valid(rating, pair)
        for item in rating["items"]:
            index = item["id"]
            role = "B" if index in pair["focus"] else "C"
            status = "visible" if index in visible else "withheld"
            counts[f"{role}_{status}"][dict(zip("XY", arms)).get(item["winner"], item["winner"])] += 1
    return counts


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), sort_keys=True, indent=2))
