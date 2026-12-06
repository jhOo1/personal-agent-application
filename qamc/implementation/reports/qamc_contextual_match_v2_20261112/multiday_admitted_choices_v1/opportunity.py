"""Measure how much of the archival error the registered writer can reach."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from compare import HERE, archived_scores, load


def audit(repo, wires):
    root = repo / "runs" / HERE.parent.name
    cards = load(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    anchors = archived_scores(cards)
    roster = load(root / "multiday_task_writer_v1/private/FROZEN.json")["requests"]
    ids = {uid for uid, _, _ in roster}
    registered = {uid for uid, _, _ in load(root / HERE.name / "private/FROZEN.json")["requests"]}
    groups = defaultdict(Counter)
    for uid in sorted(ids):
        c = cards[uid]
        prompt = wires[uid]["messages"][-1]["content"]
        sources = c["sources"]
        if prompt.startswith("{"):
            seen = json.loads(prompt)["history"]
            assert all(s in sources for s in seen)
            visible_ids = {s["memory_id"] for s in seen}
        else:
            texts = json.loads(prompt.split("<Personas>\n",1)[1].split("\n<Question>",1)[0])
            assert not texts or texts == [s["text"] for s in sources]
            visible_ids = {s["memory_id"] for s in sources} if texts else set()
        frame = c["score_frames"]["DetailedJudge"]["messages"][-1]["content"]
        roles = re.search(r"【intent】[：:]\s*([ABC]+)",frame)[1]
        counts = groups["admitted" if uid in registered else "empty"]
        assert bool(visible_ids) == (uid in registered)
        counts["tasks"] += 1
        counts[c["stratum"]] += 1
        for role,s in zip(roles,sources,strict=True):
            counts["assigned_"+role] += 1
            counts["visible_"+role] += int(s["memory_id"] in visible_ids)
        for track,n in zip(("Detailed","Figure14"),anchors[uid]["old"],strict=True):
            if n is not None:
                # Aggregate Match identifies only bounds for any individual role.
                k = roles.count("C")
                counts[track+"_C_lower"] += max(0,n-(c["positions"]-k))
                counts[track+"_C_upper"] += min(n,k)
                counts[track+"_valid"] += 1
                counts[track+"_positions"] += c["positions"]
                counts[track+"_missing_matches"] += c["positions"]-n
    return dict(groups)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]),load(Path(sys.argv[2]))),indent=2,sort_keys=True))
