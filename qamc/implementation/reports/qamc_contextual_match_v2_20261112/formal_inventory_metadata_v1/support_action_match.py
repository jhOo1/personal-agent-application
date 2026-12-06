"""Compare both archived RPEval grades on the same support-side action-review tasks."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

from frozen_support_action import read, replay


def compare(root):
    votes = {}
    replay(root, votes)
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    rows = read(Path(__file__).resolve().parents[1] / "b2_diet_query_specialist_replay_v1/ANCHOR_DEVELOPMENT_ROWS.json")
    indexed = defaultdict(list)
    for row in rows:
        indexed[row["task"], row["task_history"]].append(row)
    tasks, variants = {}, {}
    counts = defaultdict(Counter)
    for uid, card in sorted(cards.items()):
        if card["domain"] != "RPEval":
            continue
        task = json.dumps(card["task"], sort_keys=True)
        variant = json.dumps([card["task"],card["sources"]], sort_keys=True)
        pair = tasks.setdefault(task,len(tasks)+1), variants.setdefault(variant,len(variants)+1)
        if uid not in votes:
            continue
        row, = indexed[pair]
        assert row["stratum"] == card["stratum"] == "B_only"
        q, rp = row["scores"]["anchor"], row["scores"]["rp"]
        assert all(type(v) is int and 0 <= v <= row["positions"] for v in q+rp)
        group = counts["/".join(votes[uid])]
        roles = re.search(r"【intent】[：:]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        assert set(roles) <= {"A","B"} and len(roles) == row["positions"]
        group["author_B_positions"] += roles.count("B")
        group["tasks"] += 1
        group["positions"] += row["positions"]
        for i, track in enumerate(("Detailed","Figure14")):
            group[track + "_qamc"] += q[i]
            group[track + "_rp"] += rp[i]
        group["rp_ahead_both"] += all(x > y for x,y in zip(rp,q))
        group["qamc_ahead_both"] += all(x > y for x,y in zip(q,rp))
    assert len(votes) == sum(c["tasks"] for c in counts.values()) == 14
    return counts


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), sort_keys=True, indent=2))
