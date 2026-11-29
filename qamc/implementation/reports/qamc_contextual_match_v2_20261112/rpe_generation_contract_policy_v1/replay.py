"""Offline source-separated evaluation using committed answer and score records."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from policy import RULES, choose, signals

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent / "rpe_generation_contract_crossover_v1" / "RESULTS.json"


def load(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def extract(panel, archive):
    estimates = {r["uid"]: r["policies"] for r in load(archive)["rows"]}
    features = {}
    for r in panel:
        p = estimates[r["uid"]]
        f = signals(p["IPE_ONLY"]["policy"], p["MLE_ONLY"]["policy"])
        assert f["ipe_c"] == (r["route"] == "full")
        features[r["uid"]] = f
    return features


def components(rows):
    """Unify source groups sharing any candidate wire on the fixed activation path."""
    parents = {r["group"]: r["group"] for r in rows}

    def root(g):
        while parents[g] != g:
            g = parents[g]
        return g

    owner = {}
    for r in rows:
        for c in r["contracts"].values():
            h = c[r["route"]]["request_sha256"]
            a, b = sorted((root(r["group"]), root(owner.setdefault(h, r["group"]))))
            parents[b] = a
    return {r["uid"]: root(r["group"]) for r in rows}


def metrics(cell):
    d, f = cell["detail"], cell["figure"]
    detail = (d.get("match") or {}).get("matched")
    fig = f.get("matched")
    return (detail, fig, d.get("OPB"), d.get("UPB"), d.get("FM"))


def score(r, contract):
    return metrics(r["contracts"][contract][r["route"]])


def totals(rows, policy):
    vals = [score(r, policy[r["uid"]]) for r in rows]
    return [sum(v[i] for v in vals) for i in range(5)]


def fit(rows, actions):
    base = actions["never"]
    incumbent, best = "never", (0, 0, 0)
    for rule, policy in actions.items():
        gains = defaultdict(lambda: [0, 0])
        changes = 0
        for r in rows:
            u = r["uid"]
            if policy[u] == base[u]:
                continue
            changes += 1
            for i, (x, y) in enumerate(zip(score(r,policy[u])[:2],score(r,base[u])[:2])):
                gains["all"][i] += x-y
                gains[r["stratum"]][i] += x-y
        if any(min(gains[s]) < 0 for s in ("all", "B", "C")):
            continue
        key = min(gains["all"]), sum(gains["all"]), -changes
        if key > best:
            incumbent, best = rule, key
    return incumbent


def frontier(rows):
    """Exact nondominated sums for clairvoyant per-task choice of two final answers."""
    states = [(0, 0)]
    for r in rows:
        candidates = {}
        for d, f in states:
            for c in ("common", "figure17"):
                a,b = score(r,c)[:2]
                candidates[d+a] = max(candidates.get(d+a,-1),f+b)
        states = []
        previous = -1
        for d, f in sorted(candidates.items(), reverse=True):
            if f > previous:
                states.append((d,f))
                previous = f
    return states


def bounds(rows, arm, base):
    lo, hi = [0,0], [0,0]
    for r in rows:
        u, n = r["uid"], r["positions"]
        if arm[u] == base[u]:
            continue
        for i,(x,y) in enumerate(zip(score(r,arm[u])[:2],score(r,base[u])[:2])):
            lo[i] += (x if x is not None else 0) - (y if y is not None else n)
            hi[i] += (x if x is not None else n) - (y if y is not None else 0)
    return list(zip(lo,hi))


def run(rows, features):
    assert set(features) == {r["uid"] for r in rows} and len(rows) == len(features) == 96
    component = components(rows)
    groups = sorted(set(component.values()))
    valid = [r for r in rows if all(None not in score(r,c) for c in ("common","figure17"))]
    actions = {k:{u:choose(k,f) for u,f in features.items()} for k in RULES}
    rules = {g:fit([r for r in valid if component[r["uid"]]!=g],actions) for g in groups}
    oof = {u:actions[rules[g]][u] for u,g in component.items()}
    policies = {"crossfit":oof,"common":actions["always"],"figure17":actions["never"],
                "mixed":{r["uid"]:("common" if r["route"]=="full" else "figure17") for r in rows}}
    panels = {}
    for s in ("all","A","B","C"):
        sub = [r for r in valid if s=="all" or r["stratum"]==s]
        panels[s] = dict(tasks=len(sub),positions=sum(r["positions"] for r in sub),
                         totals={k:totals(sub,v) for k,v in policies.items()},
                         oracle_frontier=frontier(sub))
    # Full-history RP references may have additional missing grades; use their common denominator.
    rp = {}
    for c in ("common","figure17"):
        subset = [r for r in valid if None not in metrics(r["contracts"][c]["full"])]
        v = [metrics(r["contracts"][c]["full"]) for r in subset]
        rp[c] = dict(tasks=len(subset),positions=sum(r["positions"] for r in subset),
                     full_RP=[sum(x[i] for x in v) for i in range(5)],crossfit=totals(subset,oof))
    diffs = []
    for g in groups:
        sub = [r for r in valid if component[r["uid"]]==g]
        x,y = totals(sub,oof),totals(sub,actions["never"])
        diffs.append(dict(group=g,rule=rules[g],tasks=len(sub),delta=[x[0]-y[0],x[1]-y[1]]))
    return dict(panels=panels,full_history=rp,allocated=len(rows),original_groups=len({r["group"] for r in rows}),
                components=len(groups),fit_on_all_development=fit(valid,actions),fold_rules=dict(Counter(rules.values())),
                switched=sum(v=="common" for v in oof.values()),components_positive_both=sum(min(r["delta"])>0 for r in diffs),
                bounds_against_f17=bounds(rows,oof,actions["never"]),folds=diffs,
                choices={r["uid"]:oof[r["uid"]] for r in rows})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    panel = load(PANEL)["rows"]
    if args.extract:
        write(HERE/"FEATURES.json", extract(panel,args.extract))
    outcome = run(panel,load(HERE/"FEATURES.json"))
    if args.write:
        write(HERE/"RESULTS.json",outcome)
    else:
        assert json.loads(json.dumps(outcome)) == load(HERE/"RESULTS.json")
    for s, p in outcome["panels"].items():
        print(s,p["tasks"],p["positions"],p["totals"],p["oracle_frontier"])
    print({k:v for k,v in outcome.items() if k not in {"choices","folds","panels"}})
