"""Validate the reference comparisons against all original direct outcomes with no live client."""
import argparse
from collections import defaultdict, Counter
from hashlib import sha256
import json
from pathlib import Path

from authority_results import baseline, ADVICE
from confirmation_results import require, TRACKS, DRAWS, passed
from local_scope_results import joint_bootstrap
from support_results import load
import target_results

LOCK = "94343fe1c827963a04f7d921348551954438964212c7f81e1d6cbca9e8c01313"
COUNTS = "57fc26ad3a72fdcfeb83119a2744f5ebb92db5a3bfb82bae264714350b3300fd"
ARMS = ("repeat", "guide", "direct", "resolve")


def validate_row(row):
    require(set(row["choices"]) == set(ARMS[2:]), "Unpaired readers")
    for mask in row["choices"].values():
        if mask is not None:
            require(isinstance(mask, list) and all(type(x) is int and x in range(row["n"]) for x in mask)
                    and mask == sorted(set(mask)), "Unknown fact index")
    enabled = any(row["choices"].values())
    expected = set(ARMS) if enabled else set()
    groups = row["groups"]
    require(set(groups) == set(row["scores"]) == expected, "Missing or unplanned generation")
    if enabled:
        outputs = {}
        for a in ARMS:
            g = groups[a]
            require(type(g) is int and 0 <= g < len(ARMS), "Invalid group")
            require(outputs.setdefault(g, row["scores"][a]) == row["scores"][a],
                    "Changed shared judgment")
        for a, chosen in row["choices"].items():
            if not chosen:
                require(groups[a] == groups["repeat"], "Unchanged input regenerated")
            else:
                require(groups[a] not in (groups["guide"], groups["repeat"]), "Missing record")
        if row["choices"]["direct"] == row["choices"]["resolve"]:
            require(groups["direct"] == groups["resolve"], "Identical selections regenerated")


def reconstruct(data):
    rows = data["rows"]
    counts = {l: r["n"] for l, r in rows.items()}
    raw = json.dumps(counts, sort_keys=True, separators=(",", ":")).encode()
    require(data["version"] == LOCK and sha256(raw).hexdigest() == COUNTS, "Cohort changed")
    old, earlier, _, tracks, _, groups, _ = target_results.read(load("target"))
    positions = baseline()[-1]
    pb = {a: {i: list(v) for i, v in old["direct"].items()} for a in ARMS}
    rp = {a: dict(earlier["direct"]) for a in ARMS}
    interventions = {a: Counter() for a in ARMS}
    invalid = {a: Counter() for a in ARMS[2:]}
    for label, row in rows.items():
        validate_row(row)
        if label.startswith("rp_"):
            key = label[3:]
            require(key in positions, "Unknown advice presentation")
            track = "advice"
        else:
            i, k = map(int, label.split("-"))
            track = tracks[i]
        for a in ARMS[2:]:
            if row["choices"][a] is None:
                invalid[a][track] += 1
            if row["choices"][a]:
                interventions[a][track] += 1
        if not row["scores"]:
            continue
        interventions["repeat"][track] += 1
        interventions["guide"][track] += int(row["groups"]["guide"] != row["groups"]["repeat"])
        for a, result in row["scores"].items():
            if track == "advice":
                require(set(result) == set(ADVICE) and all(type(v) is int for v in result.values())
                        and result["Micro"] in range(positions[key]+1) and result["Macro"] in (0, 1)
                        and all(result[k] in range(6) for k in ADVICE[2:]), "Invalid advice score")
                rp[a][key] = result
            else:
                require(type(result) is int, "Missing grade")
                pb[a][i][k] = result
    return tracks, groups, pb, rp, interventions, invalid


def report(data, *, intervals=True):
    tracks, groups, pb, rp, interventions, invalid = reconstruct(data)
    hits = {a: {i: int(passed(t, pb[a][i])) for i, t in tracks.items()} for a in ARMS}
    totals, against = {}, {}
    for a in ARMS:
        passed_counts = [sum(hits[a][i] for i in tracks if tracks[i] == t) for t in TRACKS]
        mean = sum(n / d for n, d in zip(passed_counts, (200,200,100), strict=True))*100/3
        totals[a] = dict(persist=passed_counts, mean=round(mean,4),
                         advice={k: sum(x[k] for x in rp[a].values()) for k in ADVICE})
    for a in ARMS[:-1]:
        blocks = {t: defaultdict(list) for t in TRACKS}
        for i,t in tracks.items():
            blocks[t][groups[i]].append(hits["resolve"][i] - hits[a][i])
        change = {t: [sum(values.count(v) for values in blocks[t].values()) for v in (1,-1)]
                  for t in TRACKS}
        if intervals:
            change["ci_pp"] = joint_bootstrap(blocks, DRAWS)
        against[a] = change
    new, old = totals["resolve"], totals["repeat"]
    screen = (new["persist"][2] > old["persist"][2] and
              all(i >= j for i,j in zip(new["persist"],old["persist"],strict=True)) and
              new["mean"] > max(totals[a]["mean"] for a in ("guide", "direct"))
              and all(new["advice"][k] >= old["advice"][k] for k in ("Micro","Macro"))
              and new["advice"]["UPB"] <= old["advice"]["UPB"])
    return dict(results=totals, versus=against, screen=screen, interventions=interventions,
                invalid=invalid, draws=DRAWS if intervals else 0)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Statistics changed")
    print(stats["results"], stats["screen"])
