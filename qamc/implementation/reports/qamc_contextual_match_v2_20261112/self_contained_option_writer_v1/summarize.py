"""Read completed private ledgers and publish aggregates on common tasks."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys


def read(path):
    return json.loads(path.read_bytes())


def summarize(root):
    new = read(root / "self_contained_option_writer_v1/private/SETTLED.json")
    old = read(root / "feasible_fallback_writer_v1/private/SETTLED.json")
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    assert new["writers"].keys() == old["writers"].keys()
    table = defaultdict(Counter)
    for uid in new["writers"]:
        card = cards[uid]
        n = len(card["sources"])
        values = {}
        for arm, data in [("GENERAL", old), ("FEASIBLE", old), ("CONSTRUCT", new)]:
            for track in ("DetailedJudge", "Figure14Judge"):
                grade = data["grades"][track].get(uid, {}).get(arm, {})
                if grade.get("status") == "OK":
                    result = grade["match"] if track == "DetailedJudge" else grade
                    assert result["positions"] == n and 0 <= result["matched"] <= n
                    values[track + "_" + arm] = result["matched"]
        for group in ("all", card["stratum"]):
            table[group]["allocated"] += 1
            if len(values) == 6:
                table[group].update(values)
                table[group]["positions"] += n
                table[group]["common"] += 1
    usage = new["usage"]
    return dict(table=table, requests=len(usage), statuses=Counter(x["status"] for x in usage),
                tokens_reported=sum((x.get("usage") or {}).get("total_tokens", 0) for x in usage),
                usage_missing=sum(not x.get("usage") for x in usage))


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
