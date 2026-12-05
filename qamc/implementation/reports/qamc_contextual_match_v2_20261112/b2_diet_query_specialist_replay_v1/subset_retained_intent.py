"""Stratify archived strict packet inclusions by the intent of the removed records."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def analyze(runs):
    cross = runs / "b2_packet_writer_cross_v1/private"
    frozen = json.loads((cross / "FROZEN.json").read_bytes())
    settled = json.loads((cross / "SETTLED.json").read_bytes())
    cards = json.loads((runs / "figure17_memgate_wide_v1/private/FROZEN.json").read_bytes())["cards"]
    rows = {(r["uid"], r["arm"]): r for r in settled["rows"]}
    packets = defaultdict(dict)
    for uid, arm, wire in frozen["grid"]:
        if arm in ("QS", "SS"):
            assert rows[uid, arm]["writer"] == wire
            body = frozen["bodies"][wire]
            packets[uid][arm] = (body["messages"][0], json.loads(body["messages"][1]["content"]))
    groups = defaultdict(Counter)
    excluded = Counter()
    by_query = defaultdict(Counter)
    for uid, arms in packets.items():
        q, s = arms["QS"], arms["SS"]
        assert q[0] == s[0] and q[1]["task"] == s[1]["task"]
        ids = [{(r["memory_id"], r["text"]) for r in packet["history"]} for _, packet in (q, s)]
        if not (ids[0] < ids[1] or ids[1] < ids[0]):
            excluded["equal_or_incomparable"] += 1
            continue
        narrow, wide = ("QS", "SS") if ids[0] < ids[1] else ("SS", "QS")
        frame = cards[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
        assert len(labels) == cards[uid]["positions"]
        def intents(records):
            assert all(re.fullmatch(r"M[0-9]+", mid) for mid, _ in records)
            return {labels[int(mid[1:])] for mid, _ in records}
        kept = intents(ids[0] & ids[1])
        removed = intents(ids[0] ^ ids[1])
        category = ("retains_BC" if kept & set("BC") else "retains_no_BC")
        category += "/drops_A_only" if removed == {"A"} else "/drops_some_BC"
        out = groups[category]
        out["assigned"] += 1
        tracks = ("DetailedJudge", "Figure14Judge")
        a, b = [rows[uid, arm]["scores"] for arm in (narrow, wide)]
        if not all(scores.get(t) for scores in (a, b) for t in tracks):
            continue
        out["paired"] += 1
        assert all(re.fullmatch(r"M[0-9]+", mid) for mid, _ in ids[0] | ids[1])
        k = sum(labels[int(mid[1:])] in "BC" for mid, _ in ids[0] & ids[1])
        out["retained_BC_positions"] += k
        out["same_task_plan"] += q[1].get("task_expert") == s[1].get("task_expert")
        out["positions"] += len(labels)
        for t in tracks:
            out[t + "_narrow"] += a[t]["matched"]
            out[t + "_wide"] += b[t]["matched"]
            am, bm = a[t]["matched"], b[t]["matched"]
            if category == "retains_BC/drops_A_only":
                group = by_query[q[1]["task"]["query"]]
                group[t] += am - bm
                if t == tracks[0]:
                    group["tasks"] += 1
            # Allocation bounds when only total Match is recorded.
            other = len(labels) - k
            out[t + "_retained_BC_lower"] += max(0, am - other) - min(k, bm)
            out[t + "_retained_BC_upper"] += min(k, am) - max(0, bm - other)
    omissions = {}
    for track in ("DetailedJudge", "Figure14Judge"):
        total = sum(g[track] for g in by_query.values())
        remaining = [total - g[track] for g in by_query.values()]
        omissions[track] = [min(remaining), max(remaining)]
    return dict(total=len(packets), excluded=excluded, strata=groups,
                paired_retains_BC_drops_A_only_queries=len(by_query),
                omit_one_exact_query_net_range=omissions)


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2, sort_keys=True))
