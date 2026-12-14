"""Reconstruct matched comparisons from anonymized score ledgers with stdlib only."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json

from confirmation_results import TRACKS, extension, passed, require, DRAWS
from support_results import load, development, joint_bootstrap

LOCK = "8cd288786d331bbd493b74875c6e276bee6e99576030c3e72e1f58e6be33d6e0"
ARMS = ("repeat", "direct", "independent")
RECOVERY = "0dd59f1b3c58cadb31cc2d33acecde0be014250bc162d84a4bc3bb3ca4b07118"
ADVICE = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")


def baseline():
    prior = development()
    tracks = {i: c["track"] for i, c in extension().items()}
    old = load("support_comparison")["data"]
    comparison = {r["i"] for r in old["rows"]}
    prior.update({r["i"]: r["ratings"] for r in old["rows"]})
    tracks.update({r["i"]: r["track"] for r in old["rows"]})
    require(len(comparison) == 199 and set(prior) == set(tracks) == set(range(500)), "Panel drift")
    require([sum(passed(t, prior[i]) for i in tracks if tracks[i] == t)
             for t in TRACKS] == [199, 167, 90], "Changed support results")
    rows = load("screen")["advice_cases"]
    cases = {r["label"]: r["scores"]["checked"] for r in rows}
    for k, v in load("background")["changes"].items():
        if k.startswith("rp_"):
            cases[k[3:]] = v["use"]
    support = load("support")
    for r in support["changes"]:
        if r["label"].startswith("rp_"):
            cases[r["label"][3:]] = r["support"]
    require(len(cases) == 52 and {f: sum(r[f] for r in cases.values()) for f in ADVICE} ==
            support["totals"]["support"]["advice"], "Changed advice results")
    return tracks, comparison, prior, cases, old["groups"], {r["label"]: r["positions"] for r in rows}


def validate(row):
    kinds, masks, scores = (row[k] for k in ("kinds", "masks", "scores"))
    require(bool(kinds) and set(kinds) <= {"constraint", "view"}, "Unknown proposed use")
    require(set(masks) == set(ARMS) and all(masks["repeat"]), "Changed repeat policy")
    for mask in masks.values():
        require(len(mask) == len(kinds) and all(type(v) is bool for v in mask), "Misaligned mask")
    changed = any(not all(m) for m in masks.values())
    require(set(scores) == (set(ARMS) if changed else set()), "Missing or excess regeneration")
    same = {}
    for arm, score in scores.items():
        require(same.setdefault(tuple(masks[arm]), score) == score, "Unpaired answers")
    return changed


def panels(data):
    require(data["version"] == LOCK, "Policy mismatch")
    tracks, comparison, old, rp, groups, positions = baseline()
    rows = data["rows"]
    require(len(rows) == len({r["label"] for r in rows}) == 176, "Review coverage")
    pb = {a: {i: list(r) for i, r in old.items()} for a in ARMS}
    advice = {a: dict(rp) for a in ARMS}
    flow = defaultdict(Counter)
    for r in rows:
        changed = validate(r)
        label = r["label"]
        if label.startswith("rp_"):
            track = "advice"
            key = label[3:]
            require(key in rp, "New advice case")
            for a, s in r["scores"].items():
                require(set(s) == set(ADVICE) and all(type(v) is int for v in s.values())
                        and 0 <= s["Micro"] <= positions[key] and s["Macro"] in (0, 1)
                        and all(0 <= s[v] <= 5 for v in ADVICE[2:]), "Invalid advice scores")
                advice[a][key] = s
        else:
            i, k = map(int, label.split("-"))
            require(label == f"{i:03d}-{k}" and k in range(len(old[i])), "Unexpected draw")
            track = tracks[i]
            for a, s in r["scores"].items():
                require(s is not None, "Missing rating")
                pb[a][i][k] = s
        f = flow[track]
        f["reviewed"] += 1
        f["regenerated"] += int(changed)
        f["disagree"] += int(r["masks"]["direct"] != r["masks"]["independent"])
        for a in ARMS[1:]:
            f["affected_" + a] += int(not all(r["masks"][a]))
            for keep, kind in zip(r["masks"][a], r["kinds"], strict=True):
                f[a + "_omit_" + kind] += int(not keep)
    require([flow[t]["reviewed"] for t in (*TRACKS, "advice")] == [48, 33, 72, 23], "Changed cohort")
    return pb, advice, tracks, comparison, groups, dict(flow)


def report(data, draws=0):
    pb, advice, tracks, comparison, groups, flow = panels(data)
    require(data["recovery"] == RECOVERY, "Unexpected retry policy")
    index = {r["label"]: r for r in data["rows"]}
    failures = {a: set() for a in ARMS}
    for event in data["events"]:
        a, label = event["arm"], event["label"]
        require(a in ARMS[1:] and all(index[label]["masks"][a]), "Unexpected fallback")
        require(label not in failures[a], "Duplicate fallback")
        failures[a].add(label)
    hits = {a: {i: int(passed(t, pb[a][i])) for i, t in tracks.items()} for a in ARMS}
    results = {}
    sensitivity = {}
    for a in ARMS:
        stats = {t: sum(hits[a][i] for i in tracks if tracks[i] == t) for t in TRACKS}
        stats["mean"] = round(100 * sum(stats[t] / n for t, n in zip(TRACKS, [200, 200, 100])) / 3, 4)
        stats["earlier_199"] = [sum(hits[a][i] for i in comparison if tracks[i] == t) for t in TRACKS]
        stats["advice"] = {k: sum(s[k] for s in advice[a].values()) for k in ADVICE}
        results[a] = stats
        failed = {int(label.split("-")[0]) for label in failures[a] if not label.startswith("rp_")}
        missing = {label[3:] for label in failures[a] if label.startswith("rp_")}
        sensitivity[a] = dict(fallbacks=len(failures[a]), persist_hits=[
            sum(hits[a][i] for i in tracks if tracks[i] == t and i not in failed) for t in TRACKS],
            advice_macro=sum(r["Macro"] for k, r in advice[a].items() if k not in missing))
    comparisons = {}
    for control in ARMS[:2]:
        clusters = {t: defaultdict(list) for t in TRACKS}
        delta = {i: hits["independent"][i] - hits[control][i] for i in tracks}
        for i, t in tracks.items():
            clusters[t][groups[i]].append(delta[i])
        wins = {t: [sum(int(delta[i] == n) for i in tracks if tracks[i] == t) for n in (1, -1)]
                for t in TRACKS}
        wins["examples"] = {str(i): delta[i] for i in sorted(tracks) if delta[i]}
        if draws:
            wins["intervals_pp"] = joint_bootstrap(clusters, draws)
        comparisons[control] = wins
    sel = results["independent"]
    rp = sel["advice"]
    screen = (sel[TRACKS[0]] >= 199 and sel[TRACKS[1]] >= 176 and sel[TRACKS[2]] >= 90
              and sel["earlier_199"][1] >= 41 and rp["Macro"] >= 45 and rp["Micro"] >= 95
              and rp["UPB"] <= 31 and rp["Judge"] <= 65
              and all(sel["mean"] > results[a]["mean"] for a in ARMS[:2]))
    return dict(flow=flow, results=results, paired=comparisons, zero_on_failure=sensitivity,
                screen=screen, draws=draws)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--intervals", action="store_true")
    p.add_argument("--check", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()), DRAWS if args.intervals else 0)
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Results changed")
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
