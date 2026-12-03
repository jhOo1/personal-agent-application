"""Offline diagnostic on the registered 31 development letters only."""
import json
import sys
from collections import Counter
from pathlib import Path

from paired_order import load
import re


def examine(run):
    pin = load(run / "private/FROZEN.json")
    ids = pin["ids"]
    assert len(set(ids)) == len(ids) == 31 and len(set(pin["profiles"].values())) == 8
    archived = pin["old"]
    published = {uid: {} for uid in ids}
    for path in (run / "Figure13Complete/visible").glob("*/record.json"):
        record = load(path)
        uid, arm = (record["unit"][k] for k in ("root_id", "method"))
        assert record["status"] == "OK" and arm not in published[uid]
        line = load(path.with_name("response.json"))["answer"].strip().splitlines()[-1]
        published[uid][arm] = int(re.fullmatch(r"Rating:\s*\[\[([1-5])\]\]", line.strip())[1])
    tracks = {"archive": archived, "figure13": published}
    for rows in tracks.values():
        assert all(set(rows[u]) == {"QAMC", "GATE"} and
                   all(v in range(1, 6) for v in rows[u].values()) for u in ids)

    def diff(rows, uid):
        return rows[uid]["QAMC"] - rows[uid]["GATE"]

    result = {}
    for train, rows in tracks.items():
        selected = {}
        for u in ids:
            others = [v for v in ids if v != u and pin["profiles"][v] == pin["profiles"][u]]
            selected[u] = "QAMC" if sum(diff(rows, v) for v in others) > 0 else "GATE"
        result[train] = {"selected": dict(Counter(selected.values())), "scores": {
            k: sum(scores[u][selected[u]] for u in ids) for k, scores in tracks.items()}}
    both = [u for u in ids if all(diff(rows, u) > 0 for rows in tracks.values())]
    compatible = [u for u in ids if min(diff(rows, u) for rows in tracks.values()) >= 0
                  and max(diff(rows, u) for rows in tracks.values()) > 0]
    return {"leave_one_letter_out": result, "strict_two_track_QAMC_wins": len(both),
            "weak_two_track_QAMC_wins": len(compatible), "weak_wins_profiles":
            len({pin["profiles"][u] for u in compatible}), "hindsight_ceiling_vs_gate":
            {k: sum(diff(rows, u) for u in compatible) for k, rows in tracks.items()}}


if __name__ == "__main__":
    print(json.dumps(examine(Path(sys.argv[1])), indent=2))
