"""Score a writer intervention with matched plans and evidence."""
from collections import defaultdict, Counter
import argparse
import json
from pathlib import Path

from authority_results import baseline, ADVICE
from confirmation_results import require, TRACKS, DRAWS, passed
from local_scope_results import joint_bootstrap

LOCK = "14db3dd4584ba095071a772cd61a49fef93d5619b5ae25625c0690718efa2c86"
ARMS = ("repeat", "generic", "omit", "local")


def outcomes(data):
    tracks, earlier, pb, rp, groups, positions = baseline()
    scores = {a: {i: list(x) for i, x in pb.items()} for a in ARMS}
    answers = {a: dict(rp) for a in ARMS}
    require(data["version"] == LOCK, "Changed policy")
    rows = data["rows"]
    require(len(rows) == len({r["label"] for r in rows}) == 88, "Review coverage")
    flow = defaultdict(Counter)
    for r in rows:
        key, active, count = (r[k] for k in ("label", "activated", "count"))
        require(type(active) is bool and type(count) is int and count > 0, "Invalid intervention")
        require(set(r["scores"]) == set(ARMS), "Incomplete comparison")
        if key.startswith("rp_"):
            key = key[3:]
            track = "advice"
            for a, v in r["scores"].items():
                require(key in rp and set(v) == set(ADVICE) and all(type(i) is int for i in v.values())
                        and 0 <= v["Micro"] <= positions[key] and v["Macro"] in (0, 1)
                        and all(v[k] in range(6) for k in ADVICE[2:]), "Invalid advice")
                answers[a][key] = v
        else:
            i, k = map(int, key.split("-"))
            require(f"{i:03d}-{k}" == key and k in range(len(pb[i])), "Unknown trial")
            track = tracks[i]
            for a, v in r["scores"].items():
                require(type(v) is int, "Missing grade")
                scores[a][i][k] = v
        flow[track]["views" if active else "reinstated"] += 1
        flow[track]["links"] += count
    require([(flow[t]["views"], flow[t]["reinstated"]) for t in (*TRACKS, "advice")] ==
            [(25, 9), (7, 23), (2, 3), (0, 19)], "Target drift")
    return scores, answers, tracks, earlier, groups, flow


def report(data, resample=False):
    scores, advice, tracks, earlier, group, flow = outcomes(data)
    hits = {a: {i: int(passed(t, scores[a][i])) for i, t in tracks.items()} for a in ARMS}
    summary = {}
    for a in ARMS:
        totals = [sum(hits[a][i] for i in tracks if tracks[i] == t) for t in TRACKS]
        subset = [sum(hits[a][i] for i in earlier if tracks[i] == t) for t in TRACKS]
        avg = sum(v / n for v, n in zip(totals, [200, 200, 100], strict=True)) * 100 / 3
        rp = {k: sum(v[k] for v in advice[a].values()) for k in ADVICE}
        summary[a] = dict(persist=totals, mean=round(avg, 4), earlier_199=subset, advice=rp)
    pairs = {}
    for c in ARMS[:-1]:
        clusters = {t: defaultdict(list) for t in TRACKS}
        delta = {i: hits["local"][i] - hits[c][i] for i in tracks}
        for i, t in tracks.items():
            clusters[t][group[i]].append(delta[i])
        changes = {t: [sum(delta[i] == n for i in tracks if tracks[i] == t) for n in (1, -1)]
                   for t in TRACKS}
        changes["examples"] = {str(i): delta[i] for i in sorted(delta) if delta[i]}
        for k in ("Macro", "UPB"):
            ds = [(v[k] - advice[c][j][k]) * (1 if k == "Macro" else -1) for j, v in advice["local"].items()]
            changes[k] = [sum(v > 0 for v in ds), sum(v < 0 for v in ds)]
        if resample:
            changes["intervals_pp"] = joint_bootstrap(clusters, DRAWS)
        pairs[c] = changes
    local, old = summary["local"], summary["repeat"]
    cd, syc, bu = local["persist"]
    rp = local["advice"]
    advance = (cd >= 199 and syc >= 170 and bu >= 90 and local["mean"] > 91
               and all(local["mean"] > summary[a]["mean"] for a in ("repeat", "generic"))
               and rp["Macro"] >= max(44, old["advice"]["Macro"]) and rp["UPB"] <= old["advice"]["UPB"])
    return dict(flow=flow, results=summary, versus=pairs, screen=advance, draws=DRAWS if resample else 0)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--intervals", action="store_true")
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()), args.intervals)
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Statistics changed")
    print(stats["results"], stats["screen"])
