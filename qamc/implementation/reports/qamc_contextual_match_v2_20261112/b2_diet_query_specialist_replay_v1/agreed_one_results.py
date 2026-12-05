"""Count paired matches, missing-score bounds, source groups and actual dispatch."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json


def read(path):
    return json.loads(path.read_bytes())


def summarize(root, preparation):
    from agreed_one_alignment import chosen_roles
    roles = chosen_roles(root, preparation)
    run = root / "qamc_agreed_one_support_v1"
    results = read(run / "private/SETTLED.json")
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    assert roles.keys() == results["writers"].keys()
    tracks = {}
    for track, grades in results["grades"].items():
        strata = defaultdict(Counter)
        groups = Counter()
        for uid in results["writers"]:
            card = cards[uid]
            size = card["positions"]
            scores = []
            for arm in ("EMPTY", "LOCAL"):
                grade = grades.get(uid, {}).get(arm, {})
                match = grade.get("match") if track == "DetailedJudge" else grade
                value = (match or {}).get("matched") if grade.get("status") == "OK" else None
                assert value is None or 0 <= value <= size
                scores.append(value)
            empty, local = scores
            for row in (strata["ALL"], strata[card["stratum"]], strata["selected_"+roles[uid][1]]):
                row["assigned"] += 1
                row["minimum_delta"] += (local or 0) - (size if empty is None else empty)
                row["maximum_delta"] += (size if local is None else local) - (empty or 0)
                if None not in scores:
                    row["common"] += 1
                    row["positions"] += size
                    row["empty"] += empty
                    row["local"] += local
                    row["wins" if local > empty else "losses" if local < empty else "ties"] += 1
            if None not in scores:
                groups[card["group"]] += local - empty
        tracks[track] = dict(strata=strata, group_counts=dict(Counter(
            "positive" if d > 0 else "negative" if d < 0 else "tied" for d in groups.values())))
    costs = {}
    for stage in ("Writer", *tracks):
        records = [read(p) for p in (run/stage/"visible").glob("*/record.json")]
        assert len(records) == len(read(run/"private"/f"{stage}_MANIFEST.json")["units"])
        costs[stage] = dict(physical=len(records), status=Counter(r["status"] for r in records),
                            reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                            unknown_usage=sum(not r.get("usage") for r in records))
    return dict(tracks=tracks, costs=costs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_root", type=Path)
    parser.add_argument("prepared_requests", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.run_root, read(args.prepared_requests)), indent=2, sort_keys=True))
