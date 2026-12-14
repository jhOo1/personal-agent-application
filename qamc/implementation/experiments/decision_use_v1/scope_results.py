"""Assignment-only routing over the complete writer panel. No score-dependent routing."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import sys

from authority_results import ADVICE
from confirmation_results import TRACKS, DRAWS, HERE, passed, require
from effect_results import ARMS, outcomes
from local_scope_results import joint_bootstrap

sys.path.insert(0, str(HERE.parents[1] / "src"))
from qamc import assignment_scope as scope

LOCK = "08ed541f34a3341d043b23d50bddf99ce4c74928ca01d37cf6556e023639ebec"
STRATEGIES = ("direct", "swap", "direct_common", "swap_common")


def plan(ledger, assignments):
    require(ledger["version"] == LOCK, "Policy drift")
    index = ledger["assignment"]
    require(len(index) == len(assignments) == 88 and set(index) == set(assignments), "Incomplete mapping")
    flags = ledger["flags"]
    require(set(index.values()) == set(flags) == {str(i) for i in range(49)}, "Distinct tasks")
    for record in flags.values():
        require(set(record) == set(scope.READERS), "Missing decision")
        for pair in record.values():
            require(set(pair) == {"choice", "stance"} and set(pair.values()) <= set(scope.PERMISSION),
                    "Unexpected flag")
    routes = {}
    for strategy in STRATEGIES:
        kind, _, common = strategy.partition("_")
        routes[strategy] = {k: scope.route(flags[index[k]][kind], active, common_prompt=bool(common))
                            for k, active in assignments.items()}
    return routes


def read(ledger):
    effect = json.loads((HERE / "effect.json").read_bytes())
    assignments = {r["label"]: r["activated"] for r in effect["rows"]}
    routes = plan(ledger, assignments)
    pb, rp, tracks, earlier, groups, _ = outcomes(effect)
    for name, mapping in routes.items():
        pb[name] = {i: list(v) for i, v in pb["repeat"].items()}
        rp[name] = dict(rp["repeat"])
        for label, arm in mapping.items():
            if label.startswith("rp_"):
                rp[name][label[3:]] = rp[arm][label[3:]]
            else:
                i, k = map(int, label.split("-"))
                pb[name][i][k] = pb[arm][i][k]
    return routes, pb, rp, tracks, earlier, groups


def report(ledger, intervals):
    routes, pb, rp, tracks, earlier, groups = read(ledger)
    results, hits = {}, {}
    for name in (*ARMS, *STRATEGIES):
        hits[name] = {i: int(passed(t, pb[name][i])) for i, t in tracks.items()}
        n = [sum(hits[name][i] for i in tracks if tracks[i] == t) for t in TRACKS]
        before = [sum(hits[name][i] for i in earlier if tracks[i] == t) for t in TRACKS]
        mean = 100 * sum(x / m for x, m in zip(n, [200, 200, 100], strict=True)) / 3
        advice = {k: sum(v[k] for v in rp[name].values()) for k in ADVICE}
        results[name] = dict(persist=n, mean=round(mean, 4), earlier_199=before, advice=advice)
    pairs = {}
    for target, control in (("swap", "repeat"), ("swap", "direct"), ("swap_common", "direct_common")):
        c = {t: defaultdict(list) for t in TRACKS}
        for i, t in tracks.items():
            c[t][groups[i]].append(hits[target][i] - hits[control][i])
        event = {t: [sum(v.count(x) for v in c[t].values()) for x in (1, -1)] for t in TRACKS}
        if intervals:
            event["intervals_pp"] = joint_bootstrap(c, DRAWS)
        event["different_routes"] = sum(a != routes[target][k] for k, a in
                                        routes.get(control, dict.fromkeys(routes[target], control)).items())
        pairs[target + "_vs_" + control] = event
    screens = {}
    for a in scope.READERS:
        cd, syc, bu = results[a]["persist"]
        s = results[a]["advice"]
        screens[a] = (cd >= 199 and syc >= 176 and bu >= 90 and s["Macro"] >= 41
                      and s["UPB"] <= 35 and results[a]["mean"] > results["repeat"]["mean"])
    return dict(results=results, paired=pairs, screen=screens,
                routes={k: dict(Counter(v.values())) for k, v in routes.items()},
                draws=DRAWS if intervals else 0)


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
        require(json.loads(args.check.read_bytes()) == stats, "Changed result")
    print(stats["results"]["swap"], stats["results"]["direct"], stats["screen"])
