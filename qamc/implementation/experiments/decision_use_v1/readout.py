"""Offline paired comparisons. Do not evaluate incomplete trials as passes."""
from collections import Counter
import argparse
import json
from pathlib import Path

from panel import PREVIOUS, baseline as b, draws, partition, pilot
from run import ARMS, POLICY


def summarize(root, output, pilot_only):
    cards, dev, _ = partition(root)
    ids = pilot(cards, dev) if pilot_only else dev
    extension = json.loads((PREVIOUS / "extension.json").read_bytes())["extra"]
    records, counts = [], Counter()
    for i in sorted(ids):
        card = cards[i]
        ratings = extension[str(i)]["draws"].copy()
        ratings.update({arm: [] for arm in ARMS})
        active = 0
        for k in draws(card):
            f = output / "scores" / f"{i:03d}-{k}.json"
            if not f.is_file():
                raise ValueError(f"Missing draw {i}/{k}")
            row = json.loads(f.read_bytes())
            assert row["i"] == i and row["slot"] == k and row["policy"] == POLICY
            assert row["input_sha256"] == b.fill.sha([card["task"], card["sources"]])
            assert row["equal_packet"] == (row["retained"] == row["proposed"])
            if row["equal_packet"]:
                assert row["answers"]["open"] == row["answers"]["scoped"]
                assert row["ratings"]["open"] == row["ratings"]["scoped"]
            for arm in ARMS:
                ratings[arm].append(b.settle.checked_score(card["track"], row["ratings"][arm]))
            counts.update({x: row[x] for x in ("proposed", "retained", "rejected")})
            counts["draws"] += 1
            active += int(not row["equal_packet"])
        counts["changed_inputs"] += active
        passed = {arm: b.persist.verdict(card["track"], v) for arm, v in ratings.items()}
        assert all(len(v) == len(draws(card)) for v in ratings.values())
        records.append(dict(i=i, track=card["track"], changed=active, ratings=ratings, passed=passed))
    tracks = {}
    methods = [*b.persist.ARMS, *ARMS]
    for t in b.persist.TRACKS:
        group = [row for row in records if row["track"] == t]
        totals = {arm: sum(item["passed"][arm] for item in group) for arm in methods}
        pairs = {}
        for cand, comp in (("open", "QAMC"), ("scoped", "QAMC"), ("scoped", "open")):
            deltas = [int(r["passed"][cand])-int(r["passed"][comp]) for r in group]
            pairs[f"{cand}_vs_{comp}"] = dict(
                win=deltas.count(1), loss=deltas.count(-1), both=totals[cand]-deltas.count(1),
                neither=len(group)-totals[cand]-deltas.count(-1))
        tracks[t] = dict(n=len(group), passes=totals, changed=sum(r["changed"] > 0 for r in group),
                         pairs=pairs)
    means = {m: round(sum(100 * v["passes"][m] / v["n"] for v in tracks.values()) / 3, 3)
             for m in methods}
    return dict(policy=POLICY, tasks=len(ids), counts=dict(counts), tracks=tracks,
                equal_weight_percent=means, cases=records)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--panel", choices=["pilot", "development"], default="pilot")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = summarize(args.root.resolve(), args.out.resolve(), args.panel == "pilot")
    if args.save:
        b.fill.save(args.save, result)
    print(result["tasks"], result["counts"])
    for track, group in result["tracks"].items():
        print(track, group["n"], group["passes"], group["pairs"]["scoped_vs_open"])
    print("mean", result["equal_weight_percent"])
