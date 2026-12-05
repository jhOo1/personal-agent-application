"""Replay frozen four-way Match and whole-task paired changes on a joint denominator."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def load(root, study):
    return json.loads((root / study / "private/SETTLED.json").read_bytes())


def replay(root):
    new = load(root, "paired_option_synthesis_v1")
    sources = {"GENERAL": load(root, "feasible_fallback_writer_v1"),
               "CONSTRUCT": load(root, "self_contained_option_writer_v1"),
               "FREE": new, "OPTION": new}
    scores = defaultdict(Counter)
    paired = defaultdict(Counter)
    missing = Counter()
    common = positions = 0
    cards = json.loads((root / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    group_deltas = defaultdict(Counter)
    for uid in new["writers"]:
        values = {}
        for arm, source in sources.items():
            for track in ("DetailedJudge", "Figure14Judge"):
                grade = source["grades"][track].get(uid, {}).get(arm, {})
                if grade.get("status") == "OK":
                    values[track, arm] = grade.get("match", grade)
                else:
                    missing[f"{track}/{arm}"] += 1
        if len(values) != 8:
            continue
        sizes = {v["positions"] for v in values.values()}
        assert len(sizes) == 1
        positions += sizes.pop()
        common += 1
        for (track, arm), value in values.items():
            matched = value["matched"]
            scores[track][arm] += matched
            if arm != "OPTION":
                delta = values[track, "OPTION"]["matched"] - matched
                group_deltas[f"{track}/vs_{arm}"][cards[uid]["group"]] += delta
                paired[f"{track}/vs_{arm}"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    usage = new["usage"]
    return dict(allocated=len(new["writers"]), common=common, positions=positions,
                missing_scores=missing, scores=scores, paired=paired,
                common_sources=len({cards[u]["group"] for u in new["writers"]})
                if common == len(new["writers"]) else len(next(iter(group_deltas.values()), {})),
                leave_one_source_out_range={key: [sum(ds.values()) - max(ds.values()),
                                                   sum(ds.values()) - min(ds.values())]
                                            for key, ds in group_deltas.items()},
                requests=len(usage),
                statuses=Counter(x["status"] for x in usage),
                usage_missing=sum(not x.get("usage") for x in usage),
                tokens_reported=sum((x.get("usage") or {}).get("total_tokens", 0) for x in usage))


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
