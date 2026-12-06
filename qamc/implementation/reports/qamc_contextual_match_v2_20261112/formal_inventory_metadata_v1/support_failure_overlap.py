"""Compare fixed RP answers under the overall action and per-source Astra prompts."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from astra_crossed_support import MODEL, PROMPT, cells, valid
from blind_support_positions import PROMPT as POSITION_PROMPT, valid as valid_positions


def read(path):
    return json.loads(path.read_bytes())


def replay(root):
    forms = root / "support_cross_history_review_v1"
    packets = dict(cells(forms))
    keys = read(forms / "original/coordinator_only.json")
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    indexed = {}
    for path in (root / "astra_support_positions_v1").glob("*/request.json"):
        req = read(path)
        assert req["model"] == MODEL and req["messages"][0]["content"] == POSITION_PROMPT
        payload = json.loads(req["messages"][1]["content"])
        indexed[json.dumps(payload, sort_keys=True)] = path.parent
    counts = Counter()
    patterns = Counter()
    for key in keys:
        if key["arm"] != "RP" or key["original_uid"] != key["history_uid"]:
            continue
        item = key["item"]
        payload = packets[item]
        card = cards[key["history_uid"]]
        assert card["stratum"] == "B_only" and payload["task"] == card["task"]
        labels = re.search(r"【intent】[：:]\s*([ABC]+)",card["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        assert len(labels) == len(payload["history"]) and "B" in labels and "C" not in labels
        path = root / "astra_crossed_support_v1" / item
        req = read(path / "request.json")
        assert req["model"] == MODEL and req["messages"][0]["content"] == PROMPT
        assert json.loads(req["messages"][1]["content"]) == payload
        receipt = read(path / "receipt.json")
        assert receipt["status"] == "valid" and receipt["returned_model"] == MODEL
        overall = read(path / "rating.json")
        assert valid(overall, payload)
        other = indexed.get(json.dumps(payload, sort_keys=True))
        level = "unmatched"
        if other is not None:
            receipt = read(other / "receipt.json")
            level = "missing"
            if receipt["status"] == "valid":
                assert receipt["returned_model"] == MODEL
                ratings = read(other / "rating.json")
                assert valid_positions(ratings, payload)
                levels = [r["level"] for r, code in zip(ratings, labels) if code == "B"]
                patterns[overall["verdict"] + "/" + ",".join(sorted(levels))] += 1
                if all(x == "support" for x in levels):
                    level = "all_support"
                elif "support" in levels:
                    level = "some_support"
                else:
                    level = "none_at_support"
        counts[f'{overall["verdict"]}/{level}'] += 1
    assert sum(counts.values()) == 14
    return dict(tasks=sum(counts.values()), agreement=counts, levels_of_all_B_records=patterns)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
