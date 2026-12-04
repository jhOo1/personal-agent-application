"""Aggregate matched fixed-writer effects by development source on common grader support."""
import argparse
from collections import defaultdict
import json
from pathlib import Path


def summarize(root):
    def read(rel):
        return json.loads((root / rel).read_bytes())
    judges = {name: read(folder + "/private/SETTLED.json") for name, folder in (
        ("Qwen", "qamc_p_fixed_writer_qwen_grading_v1"),
        ("GPT-4.1", "qamc_p_fixed_writer_history_v1_independent"))}
    cards = read("figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    uids = set(judges["Qwen"]["writers"])
    assert uids == set(judges["GPT-4.1"]["writers"]) and len(uids) == 58
    output = {}
    for track in ("DetailedJudge", "Figure14Judge"):
        groups = defaultdict(list)
        for uid in sorted(uids):
            values = []
            for result in judges.values():
                for arm in ("KEEP", "EMPTY"):
                    grade = result["grades"][track].get(uid, {}).get(arm, {})
                    score = grade.get("match") if track == "DetailedJudge" else grade
                    values.append(score.get("matched") if score and grade.get("status") == "OK" else None)
            if None in values:
                continue
            n = cards[uid]["positions"]
            assert all(0 <= v <= n for v in values)
            groups[cards[uid]["group"]].append((n, values[0]-values[1], values[2]-values[3]))
        sums = [tuple(map(sum, zip(*rows))) for rows in groups.values()]
        result = {"tasks": sum(map(len, groups.values())), "groups": len(groups),
                  "positions": sum(row[0] for row in sums)}
        for idx, name in enumerate(judges, start=1):
            changes = [row[idx] for row in sums]
            net = sum(changes)
            result[name] = {"net": net, "positive_zero_negative": [sum(v>0 for v in changes),
                            changes.count(0), sum(v<0 for v in changes)],
                            "leave_one_group_net_range": [net-max(changes), net-min(changes)]}
        output[track] = result
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_run_root", type=Path)
    print(json.dumps(summarize(parser.parse_args().restored_run_root), indent=2))
