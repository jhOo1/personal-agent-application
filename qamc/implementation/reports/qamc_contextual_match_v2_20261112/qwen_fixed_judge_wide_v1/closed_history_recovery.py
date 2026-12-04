"""Compare existing Figure 17 native and full-history deliveries on closed development tasks."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def count(row, arm, track):
    grade = row["arms"][arm]["scores"][track]
    payload = grade.get("match") if track == "DetailedJudge" else grade
    if grade["status"] == "OK" and payload and payload.get("positions") == row["positions"]:
        return payload.get("matched")


def summarize(root):
    names = ("qwen_fixed_judge_wide_v1", "figure17_memgate_wide_v1")
    datasets = []
    for name in names:
        rows = json.loads((root / name / "private/SETTLED.json").read_bytes())["rows"]
        data = {r["uid"]: r for r in rows}
        assert len(data) == len(rows) == 178
        datasets.append(data)
    qwen, gpt = datasets
    assert qwen.keys() == gpt.keys()
    totals = defaultdict(Counter)
    for uid, row in qwen.items():
        assert all(row[k] == gpt[uid][k] for k in ("history_open", "positions", "group", "stratum"))
        if row["history_open"]:
            continue
        out = totals[row["stratum"]]
        out["assigned"] += 1
        outcomes = []
        for data in datasets:
            for track in ("DetailedJudge", "Figure14Judge"):
                outcomes.append(tuple(count(data[uid], a, track) for a in ("NATIVE", "FULL")))
        if any(None in pair for pair in outcomes):
            continue
        out["common"] += 1
        out["positions"] += row["positions"]
        deltas = [f-n for n,f in outcomes]
        for key, delta in zip(("qwen_detailed","qwen_fig14","gpt_detailed","gpt_fig14"), deltas):
            out[key] += delta
        out["all_four_gain"] += int(min(deltas)>0)
        out["all_four_loss"] += int(max(deltas)<0)
        out["all_four_tie"] += int(not any(deltas))
        out["nonnegative_gain_each_judge"] += int(min(deltas)>=0 and max(deltas[:2])>0 and max(deltas[2:])>0)
    return dict(totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(summarize(parser.parse_args().root), indent=2, sort_keys=True))
