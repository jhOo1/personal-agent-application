"""Check a sparse writer intervention against all 500 tasks and every original draw."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter, defaultdict
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[1]/"src")]
from confirmation_results import passed, require, TRACKS, DRAWS, SEED
from local_scope_results import joint_bootstrap
from support_results import load
from qamc.independent_check import CHECKS
import referent_recovery_results as prior


LOCK = "a27b32fd5cde6befb8f3eb03a06571b2cb929aa5d9662e3d2003ae3c6c83804d"
ARMS = ("repeat", "general", "local")
NONACTIVE = ("pass", "invalid")


def baseline():
    recovery = prior.rebuild(load("referent_recovery"))
    tracks, groups, results, *_ = prior.strict.reconstruct(recovery)
    empty = {label for label,x in load("target_exposure")["observations"].items()
             if not x["uses"] and not recovery["rows"].get(label,{}).get("choices",{}).get("resolve")}
    require(len(empty) == 1031 and len({l.split("-")[0] for l in empty}) == 361,
            "Changed writer inputs")
    require(Counter(tracks.values()) == dict(zip(TRACKS, (200,200,100))), "Wrong panel")
    return tracks, groups, results["resolve"], empty


def apply(data):
    tracks, groups, base, labels = baseline()
    require(data["version"] == LOCK and set(data["rows"]) == labels, "Unmatched assignments")
    scores = {a:{i:list(s) for i,s in base.items()} for a in ("previous", *ARMS)}
    observed, slots, reader = {}, Counter(), {}
    for label,r in data["rows"].items():
        i,k = map(int,label.split("-"))
        tag = r["test"]
        require(set(r) == {"test","scores"} and (tag in NONACTIVE or tag in CHECKS), "Unknown type")
        require(reader.setdefault(i,tag)==tag, "A task received different tests")
        if tag in NONACTIVE:
            require(r["scores"] == {}, "Rewrote an ineligible position")
            continue
        require(set(r["scores"]) == set(ARMS), "Missing paired generation")
        observed[i] = tag
        slots[tracks[i]] += 1
        for arm,s in r["scores"].items():
            require(type(s) is int and s in range(1,4 if tracks[i] == TRACKS[-1] else 6), "Invalid rating")
            scores[arm][i][k] = s
    for v in scores.values():
        for i,t in tracks.items():
            require(None not in v[i], "Incomplete task")
            passed(t,v[i])
    return tracks, groups, scores, observed, reader, slots


def contrasts(tracks, groups, hits, observed, lhs, rhs, intervals):
    delta = {i:hits[lhs][i] - hits[rhs][i] for i in tracks}
    cells = {t:defaultdict(list) for t in TRACKS}
    changes = {}
    for i,t in tracks.items():
        require(i in observed or not delta[i], "Change outside intervention")
        cells[t][groups[i]].append(delta[i])
    for t in TRACKS:
        diffs = [delta[i] for i in tracks if tracks[i]==t]
        changes[t] = dict(wins=diffs.count(1),losses=diffs.count(-1),
                          points=round(100*sum(diffs)/len(diffs),4))
    changes["mean"] = round(sum(changes[t]["points"] for t in TRACKS)/3,4)
    changes["by_test"] = {}
    for name in sorted(set(observed.values())):
        v = [delta[i] for i,test in observed.items() if test==name]
        changes["by_test"][name] = dict(n=len(v),wins=v.count(1),losses=v.count(-1))
    if intervals:
        changes["ci"] = joint_bootstrap(cells,DRAWS)
    return changes


def report(data, intervals=True):
    tracks, groups, scores, observed, reader, slots = apply(data)
    hits = {a:{i:int(passed(t,v[i])) for i,t in tracks.items()} for a,v in scores.items()}
    outcomes, diffs = {}, {}
    for a,h in hits.items():
        n = [sum(h[i] for i in tracks if tracks[i]==t) for t in TRACKS]
        mean = sum(x/y for x,y in zip(n,(200,200,100),strict=True))*100/3
        affected = [sum(h[i] for i in observed if tracks[i]==t) for t in TRACKS]
        outcomes[a] = dict(passes=n,mean=round(mean,4),affected=affected)
    for base in ("previous", "repeat", "general"):
        diffs[base] = contrasts(tracks,groups,hits,observed,"local",base,intervals)
    joint = all(diffs[b][TRACKS[1]]["points"] > 0 and
                all(diffs[b][k]["points"] >= 0 for k in (TRACKS[0], TRACKS[-1]))
                for b in ("repeat","general"))
    tests = {t:dict(Counter(name for i,name in reader.items() if tracks[i]==t)) for t in TRACKS}
    screen = joint and diffs["repeat"]["ci"]["mean"][0] > 0 if intervals else None
    return dict(tests=tests, tasks=len(observed), draws=dict(slots), results=outcomes,
                differences=diffs,screen=screen,seed=SEED,samples=DRAWS if intervals else 0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(stats == json.loads(args.check.read_bytes()), "Different result")
    print(stats["tasks"], stats["draws"], stats["results"], stats["screen"])
    for name, change in stats["differences"].items():
        print(name, change["mean"],change["ci"]["mean"])
