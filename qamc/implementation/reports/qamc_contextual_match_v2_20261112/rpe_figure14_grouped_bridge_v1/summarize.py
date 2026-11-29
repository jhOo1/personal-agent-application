"""Paired summaries for the archived RPEval endpoints under two scoring contracts."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

FULL = "RPR_PAPER_FULL"
ZERO = "TASK_ONLY"
ROUTED = "IPE_C"
METHODS = (ROUTED,FULL,ZERO)


def add(acc, values, n):
    acc.update(tasks=1, positions=n)
    for method in METHODS:
        acc[f"{method}/match"] += values[method]
        acc[f"{method}/exact"] += values[method] == n
    for other in (FULL,ZERO):
        delta = values[ROUTED] - values[other]
        result = "win" if delta > 0 else "loss" if delta < 0 else "tie"
        acc[f"{other}/{result}"] += 1


def clustered(values):
    """Resample entire archived source groups, reporting percentage point differences."""
    if not values:
        return None
    rng = random.Random(1129)
    samples = []
    for _ in range(10000):
        groups = rng.choices(values,k=len(values))
        samples.append(100 * sum(delta for delta,_ in groups) / sum(n for _,n in groups))
    samples.sort()
    return [round(samples[i],3) for i in (249,9749)]


def summarize(result):
    rows = result["rows"]
    assert len(rows) == len({r["uid"] for r in rows}) == 96
    assert len({(r["group"],r["stratum"]) for r in rows}) == 96
    assert len({r["group"] for r in rows}) == 44
    names = ("adapted","figure14")
    paired = defaultdict(Counter)
    allocated = defaultdict(Counter)
    raw = defaultdict(Counter)
    by_source = defaultdict(lambda: defaultdict(Counter))
    intervals = defaultdict(Counter)
    directional = defaultdict(Counter)
    oracle = defaultdict(Counter)
    beneficial_groups = defaultdict(set)
    for row in rows:
        stratum,n,route = row["stratum"],row["positions"],row["route"]
        figure = {m:row["paper"][m].get("matched") if row["paper"][m]["status"]=="OK" else None
                  for m in METHODS}
        adapted = row["detail"]
        assert figure[ROUTED] == figure[route] and adapted[ROUTED] == adapted[route]
        valid = all(v is not None for v in figure.values())
        if valid:
            rival = ZERO if route == FULL else FULL
            differences = tuple(scoring[rival] - scoring[ROUTED] for scoring in (adapted,figure))
            for label in ("all",stratum):
                current = oracle[label]
                current.update(tasks=1)
                current["adapted_max_gain"] += max(0,differences[0])
                current["figure14_max_gain"] += max(0,differences[1])
                if min(differences) >= 0 and max(differences) > 0:
                    current.update(tasks_non_regressing_both=1)
                    beneficial_groups[label].add(row["group"])
                    for judge, delta in zip(names,differences):
                        current[judge+"_gain_under_joint_protection"] += delta
        for label in ("all",stratum):
            allocated[label].update(tasks=1,positions=n,active=route==FULL,common=int(valid))
            for method in METHODS:
                if figure[method] is not None:
                    raw[label][f"{method}/valid"] += 1
                    raw[label][f"{method}/all_zero_rows"] += figure[method]==0
                for key,value in row["paper"][method].get("severity",{}).items():
                    raw[label][f"{method}/{key}/sum"] += value
                    raw[label][f"{method}/{key}/n"] += 1
            for other in (FULL,ZERO):
                a,b = figure[ROUTED],figure[other]
                low,high = ((0,0) if other == route else
                            ((a if a is not None else 0)-(b if b is not None else n),
                             (a if a is not None else n)-(b if b is not None else 0)))
                intervals[label][other+"/low"] += low
                intervals[label][other+"/high"] += high
            if valid:
                for name,values in zip(names,(adapted,figure)):
                    add(paired[f"{label}/{name}"],values,n)
                    if not any(row["flags"].values()):
                        add(paired[f"{label}/{name}/no_adapted_flags"],values,n)
                for other in (FULL,ZERO):
                    sign = lambda x: "win" if x>0 else "loss" if x<0 else "tie"
                    direction = tuple(sign(v[ROUTED]-v[other]) for v in (adapted,figure))
                    directional[f"{label}/{other}"]["/".join(direction)] += 1
        # A cell is included once in the overall group resampling.
        if valid:
            for name,values in zip(names,(adapted,figure)):
                add(by_source[name][row["group"]],values,n)
    bootstrap = {}
    for name,board in by_source.items():
        for other in (FULL,ZERO):
            bootstrap[f"{name}/{other}"] = clustered([(cnt[f"{ROUTED}/match"]-cnt[f"{other}/match"],cnt["positions"])
                                                       for cnt in board.values()])
    contracts = Counter(row["paper"][method]["status"] for row in rows for method in (FULL,ZERO))
    reused = sum(r["origins"][m]["reused"] for r in rows for m in (FULL,ZERO))
    assert sum(result["status"].values()) == result["calls"] and result["calls"] + reused == len(rows)*2
    for label, groups in beneficial_groups.items():
        oracle[label]["groups_non_regressing_both"] = len(groups)
    return dict(allocated=allocated,paired=paired,raw_paper=raw,figure_gap_missing_bounds=intervals,
                directions_adapted_then_figure14=directional,retrospective_switch_oracle=oracle,by_group=by_source,
                group_bootstrap_difference_pp=bootstrap,contracts=contracts,reused=reused)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("result",type=Path,nargs="?",default=Path(__file__).with_name("RESULTS.json"))
    a = p.parse_args()
    print(json.dumps(summarize(json.loads(a.result.read_bytes())),indent=2,sort_keys=True))
