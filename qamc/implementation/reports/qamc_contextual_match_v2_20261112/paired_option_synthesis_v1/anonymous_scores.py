"""Export anonymous groups of paired score counts, without identifiers or raw material."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from summarize import load


def export(root):
    new = load(root, "paired_option_synthesis_v1")
    sources = [load(root, "feasible_fallback_writer_v1"), load(root, "self_contained_option_writer_v1"), new, new]
    cards = json.loads((root / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    arms = ["GENERAL", "CONSTRUCT", "FREE", "OPTION"]
    groups = defaultdict(list)
    for uid in new["writers"]:
        row = {}
        for track in ("DetailedJudge", "Figure14Judge"):
            scores = []
            for arm, source in zip(arms, sources):
                grade = source["grades"][track][uid][arm]
                assert grade["status"] == "OK"
                value = grade.get("match", grade)
                assert value["positions"] == len(cards[uid]["sources"])
                scores.append(value["matched"])
            row[track] = scores
        row["positions"] = len(cards[uid]["sources"])
        groups[cards[uid]["group"]].append(row)
    return {"arms": arms, "groups": sorted((sorted(rows, key=json.dumps) for rows in groups.values()), key=json.dumps)}


if __name__ == "__main__":
    print(json.dumps(export(Path(sys.argv[1])), sort_keys=True, indent=2))
