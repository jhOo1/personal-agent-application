"""Recompute two waves and each grader separately. Share the actual selected output."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import TRACKS, require, passed
from support_results import load
from commission_results import panels

LOCK = "e312d6cfe74b1282203ef464af74a2d4f31c838b2f416a0ac6928378545eb5a3"
OTHERS = ("glm-5.3-flash", "deepseek-flash")
MAIN = "qwen3.8-flash-next"
ARMS = ("repeat", "assigned", "veto")


def selected(data, wave, judge, old):
    def get(key):
        if judge in OTHERS:
            return data["other"][judge][wave + "_" + key]
        if wave == "old":
            return {a: old[key]["scores"][a] for a in ARMS[:2]}
        return data["rows"][key]["scores"]

    ratings = {k: get(k) for k in old}
    switches = {k: (r["same"]["blank"] if wave == "old" else data["rows"][k]["veto"])
                for k, r in old.items()}
    require(all(type(b) is bool for b in switches.values()), "Unknown gate state")
    for key, scores in ratings.items():
        require(set(scores) == set(ARMS[:2]) and all(type(s) is int for s in scores.values()),
                "Incomplete paired ratings")
        source = "assigned" if switches[key] else "repeat"
        ratings[key] = dict(scores, veto=scores[source])
    return switches, ratings


def evaluate(tracks, old, active, switches, scores, all_tasks):
    result = {}
    for a in ARMS:
        outcome = {}
        for i in active:
            values = [scores[f"{i:03d}-{k}"][a] for k in range(len(old[i]))]
            outcome[i] = passed(tracks[i], values)
        result[a] = {i for i in outcome if outcome[i]}
    counts = {a: [sum(tracks[i] == t for i in good) for t in TRACKS] for a, good in result.items()}
    delta = {a: dict(gains=sorted(result["veto"] - result[a]), losses=sorted(result[a] - result["veto"]),
                    difference=[x - y for x,y in zip(counts["veto"],counts[a],strict=True)])
             for a in ARMS[:2]}
    info = dict(tasks=counts, relative_to=delta)
    if not all_tasks:
        return info
    # Include exactly the switched slots. Every other task and draw retains its frozen grade.
    fixed = {i:list(s) for i, s in old.items()}
    for key, changed in switches.items():
        if changed:
            i, k = map(int, key.split("-"))
            fixed[i][k] = scores[key]["assigned"]
    good = {i for i,v in fixed.items() if passed(tracks[i], v)}
    base = {i for i,v in old.items() if passed(tracks[i], v)}
    n = [sum(tracks[i] == t for i in good) for t in TRACKS]
    info["actual"] = dict(passes=n, mean=round((n[0]+n[1]+2*n[2])/6, 4),
                          gains=sorted(good-base), losses=sorted(base-good))
    return info


def report(data):
    original = load("commission")
    t, _, reference, active = panels(original)
    rows = original["rows"]
    keys = {w + "_" + k for w in ("old", "new") for k in rows}
    require(data["version"] == LOCK and set(data["rows"]) == set(rows) and
            set(data["other"]) == set(OTHERS) and all(set(g) == keys for g in data["other"].values()),
            "Different cohorts")
    result, checks = {}, {}
    gates = {}
    for wave in ("old", "new"):
        out = result[wave] = {}
        for judge in (MAIN, *OTHERS):
            switches, scores = selected(data, wave, judge, rows)
            require(gates.setdefault(wave, switches) == switches, "Judges changed the switch")
            current = evaluate(t, reference["previous"], active, switches, scores, judge == MAIN)
            out[judge] = current
            change = current["relative_to"]["repeat"]["difference"]
            if judge == MAIN or wave == "new":
                checks[wave + "_" + judge] = min(change) >= 0 and change[1] >= (2 if judge == MAIN else 1)
        out["switches"] = [sum(v and t[int(k.split("-")[0])] == track for k,v in gates[wave].items())
                           for track in TRACKS]
    n = result["new"][MAIN]["actual"]["passes"]
    checks["full"] = n[0] >= 199 and n[1] > 176 and n[2] >= 93
    return dict(waves=result, checks=checks, stable=sum(gates["old"][k] == gates["new"][k] for k in rows),
                advance=all(checks.values()))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "veto.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(result == load("veto_stats"), "Totals changed")
    print(result["checks"], result["waves"]["new"][MAIN])
