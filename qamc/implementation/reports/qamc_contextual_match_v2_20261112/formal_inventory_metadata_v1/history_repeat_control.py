"""Compare a second history and an identical repeat against the same first verdict."""
from collections import Counter
import json
from pathlib import Path
import sys

from astra_crossed_support import cells, MODEL, PROMPT, valid


def read(path):
    return json.loads(path.read_bytes())


def replay(runs):
    forms = runs / "support_cross_history_review_v1"
    receipts = runs / "astra_crossed_support_v1"
    forms_by_id = dict(cells(forms))
    keys = read(forms / "original/coordinator_only.json")
    by_id = {r["item"]:r for r in keys}
    pairs = Counter()
    judgments = Counter()
    def vote(item):
        dest = receipts/item
        req = read(dest/"request.json")
        data = forms_by_id[item]
        assert json.loads(req["messages"][1]["content"]) == data
        assert req["messages"][0]["content"] == PROMPT and req["model"] == MODEL
        receipt = read(dest/"receipt.json")
        if receipt["status"] != "valid":
            return "missing"
        obj = read(dest/"rating.json")
        assert valid(obj, data) and receipt["returned_model"] == MODEL
        return obj["verdict"]

    repeat_keys = read(forms/"independent_repeat/coordinator_only.json")
    assert len(repeat_keys) == len({by_id[k["first"]]["family"] for k in repeat_keys}) == 14
    for k in repeat_keys:
        first, repeat = k["first"], k["repeat"]
        home = by_id[first]
        other, = [r["item"] for r in keys if r["family"] == home["family"]
                  and r["arm"] == home["arm"] and r["item"] != first]
        a,b,c = (forms_by_id[item] for item in (first,repeat,other))
        assert a == b and a["task"] == c["task"] and a["answer"] == c["answer"] and a["history"] != c["history"]
        v,w,x = map(vote,(first,repeat,other))
        judgments[f"{v}/{w}/{x}"] += 1
        if {v,w,x} <= {"pass","fail"}:
            pairs[f"repeat_{int(w!=v)}_other_{int(x!=v)}"] += 1
    return dict(assigned=len(repeat_keys), complete=sum(pairs.values()), changes=pairs,
                first_duplicate_other_history=judgments)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2,sort_keys=True))
