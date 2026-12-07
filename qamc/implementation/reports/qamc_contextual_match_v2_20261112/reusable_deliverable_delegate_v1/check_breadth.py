"""Check unchanged dispatch against first-deployment development receipts."""
import json
import sys
from collections import Counter
from pathlib import Path

from policy import dispatch


def read(path):
    return json.loads(path.read_bytes())


def main(original):
    here = Path(__file__).resolve().parent
    runs = original / "runs" / here.parent.name
    cards = read(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    study = "persist_breadth_live_competition_v1"
    rows = read(here.parent / study / "RESULTS.json")["rows"]
    first = [r for r in rows if r["draw"] == 1 and r["arm"] == "SELECTED"]
    assert len(first) == len({r["group"] for r in first}) == 49
    counts = Counter()
    triggers = Counter()
    visible = runs / study / "D1Actor/visible"
    receipts = {read(p)["request_sha256"]: p.parent for p in visible.glob("*/record.json")}

    for row in first:
        wires = [r["wire_sha256"] for r in rows if r["uid"] == row["uid"]
                 and r["draw"] == 1 and r["wire_sha256"] in receipts]
        queries = {read(receipts[w] / "request.json")["messages"][-1]["content"] for w in wires}
        query, = queries
        cohort = "previous" if row["uid"] in cards else "additional"
        if cohort == "previous":
            assert query == cards[row["uid"]]["task"]["query"]
        key = (cohort, row["track"])
        counts[key] += 1
        if dispatch({"query": query}, [], selected_writer=lambda *_: True,
                    incumbent_writer=lambda *_: False):
            triggers[key] += 1
            if cohort == "additional":
                for arm in ("SELECTED", "MEMGATE"):
                    draws = sorted((r for r in rows if r["uid"] == row["uid"] and r["arm"] == arm),
                                   key=lambda r: r["draw"])
                    assert [r["draw"] for r in draws] == [1, 2, 3]
                    print(arm, [(r["shown"], r["Qwen"], r["GPT"]) for r in draws])
    for key in sorted(counts):
        print(*key, triggers[key], counts[key])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
