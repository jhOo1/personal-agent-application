"""Describe residual KEEP feasibility penalties on all enrolled driving-history tasks."""
from collections import Counter
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def summarize(root):
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    judges = [read(root / folder / "private/SETTLED.json") for folder in (
        "qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_fixed_writer_history_v1_independent")]
    assert set(judges[0]["writers"]) == set(judges[1]["writers"])
    roster = [uid for uid in judges[0]["writers"] if cards[uid]["stratum"] == "contains_C"]
    counts = Counter()
    for uid in roster:
        values = []
        for judge in judges:
            entry = judge["grades"]["DetailedJudge"].get(uid, {}).get("KEEP", {})
            rating = entry.get("FM")
            if entry.get("status") == "OK" and type(rating) is int and 0 <= rating <= 5:
                values.append(rating)
        if len(values) == 2:
            counts[tuple(values)] += 1
    result = {}
    for threshold in range(1, 6):
        result[threshold] = dict(qwen=sum(n for (q,g),n in counts.items() if q >= threshold),
                                 gpt=sum(n for (q,g),n in counts.items() if g >= threshold),
                                 both=sum(n for (q,g),n in counts.items() if min(q,g) >= threshold))
    return dict(assigned=len(roster), common=sum(counts.values()), thresholds=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    print(json.dumps(summarize(parser.parse_args().runs), indent=2))
