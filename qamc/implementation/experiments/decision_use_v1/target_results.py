"""Compare a frozen assignment reader with the same reader plus role-sensitive routing."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json

from scope_results import scope, TRACKS, ADVICE, DRAWS, passed, require, joint_bootstrap
from authority_results import baseline
from support_results import load
from qamc import decision_target as policy

LOCK = "5fed2e0f41a99c6d72444bba3c8f7fa76a4d0aa3fd4cc0889f743f3944f62ac7"
ARMS = ("repeat", "previous", "direct", "target")


def routed(flags, role):
    active = role != "restriction"
    return dict(repeat="repeat", previous=scope.route(flags["swap"], active),
                direct=policy.route(flags["direct"], role), target=policy.route(flags["swap"], role))


def read(data, *, replay=False):
    require(data["version"] == LOCK, "Wrong version")
    rows = data["groups"]
    assignment = load("scope")
    panel = {r["label"]: r for r in load("effect")["rows"]}
    require(len(rows) == 49 and set(rows) == set(assignment["flags"]), "Changed assignment")
    track, subset, old, rp, clusters, positions = baseline()
    pb = {a: {i: list(v) for i, v in old.items()} for a in ARMS}
    advice = {a: dict(rp) for a in ARMS}
    chosen = {a: {} for a in ARMS}
    roles = Counter()
    for i, group in rows.items():
        labels = {k for k, j in assignment["assignment"].items() if j == i}
        require(set(group["rows"]) == labels, "Misaligned group")
        flags = assignment["flags"][i] if replay else group["flags"]
        require(set(flags) == {"direct", "swap"}, "Missing reader")
        for l, r in group["rows"].items():
            role = r["role"]
            require(role in ("restriction", "context", "voice")
                    and (role != "restriction") == panel[l]["activated"], "Unknown role")
            roles[role] += 1
            routes = routed(flags, role)
            scores = panel[l]["scores"] if replay else r["scores"]
            require(replay or set(routes.values()) == set(scores), "Unused or missing response")
            for a, name in routes.items():
                chosen[a][l] = name
                v = scores[name]
                if l.startswith("rp_"):
                    key = l[3:]
                    require(key in rp and set(v) == set(ADVICE) and all(type(n) is int for n in v.values())
                            and 0 <= v["Micro"] <= positions[key] and v["Macro"] in (0, 1)
                            and all(v[f] in range(6) for f in ADVICE[2:]), "Invalid advice")
                    advice[a][key] = v
                else:
                    j, k = map(int, l.split("-"))
                    require(type(v) is int, "Incomplete persistence grade")
                    pb[a][j][k] = v
    require(sum(roles.values()) == 88, "Missing position")
    return pb, advice, chosen, track, subset, clusters, roles


def table(data, *, replay, intervals):
    pb, advice, choices, track, subset, clusters, roles = read(data, replay=replay)
    hits, totals, pairs = {}, {}, {}
    for a in ARMS:
        hits[a] = {i: int(passed(t, pb[a][i])) for i, t in track.items()}
        good = [sum(hits[a][i] for i in track if track[i] == t) for t in TRACKS]
        first = [sum(hits[a][i] for i in subset if track[i] == t) for t in TRACKS]
        mean = sum(n / d for n, d in zip(good, (200, 200, 100), strict=True)) * 100 / 3
        rp = {k: sum(r[k] for r in advice[a].values()) for k in ADVICE}
        totals[a] = dict(persist=good, earlier_199=first, mean=round(mean, 4), advice=rp)
    for a in ARMS[:-1]:
        blocks = {t: defaultdict(list) for t in TRACKS}
        for i, t in track.items():
            blocks[t][clusters[i]].append(hits["target"][i] - hits[a][i])
        diff = {t: [sum(v.count(x) for v in blocks[t].values()) for x in (1, -1)] for t in TRACKS}
        diff["different_routes"] = sum(choices[a][k] != v for k, v in choices["target"].items())
        if intervals:
            diff["ci_pp"] = joint_bootstrap(blocks, DRAWS)
        pairs[a] = diff
    target = totals["target"]
    cd, syc, bu = target["persist"]
    old = totals["repeat"]
    passed_screen = (cd >= 199 and syc >= 176 and bu >= 90 and target["mean"] > old["mean"]
                     and target["advice"]["Macro"] >= old["advice"]["Macro"]
                     and target["advice"]["UPB"] <= old["advice"]["UPB"])
    return dict(results=totals, roles=roles, paired=pairs, screen=passed_screen)


def report(data, intervals):
    return dict(development=table(data, replay=True, intervals=False),
                repeat=table(data, replay=False, intervals=intervals), draws=DRAWS if intervals else 0)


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
        require(stats == json.loads(args.check.read_bytes()), "Score drift")
    print(stats["development"]["results"]["target"], stats["repeat"]["results"], stats["repeat"]["screen"])
