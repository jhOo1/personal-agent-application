"""Group-out fitting with the original generator as the protected reference."""
from collections import Counter, defaultdict
from itertools import combinations
import sys

from policy import CONDITIONS, RULES, choose
from replay import HERE, PANEL, bounds, components, load, score, totals, write


def signature(f):
    return "".join(str(int(f[k])) for k in CONDITIONS)


def fit_tables(rows, features):
    strata = "ABC"
    value = defaultdict(lambda: [0]*6)
    counts = Counter()
    flag = {}
    for r in rows:
        f = features[r["uid"]]
        k = signature(f)
        flag[k] = f
        counts[k] += 1
        i = 2*strata.index(r["stratum"])
        for j,(a,b) in enumerate(zip(score(r,"figure17")[:2],score(r,"common")[:2])):
            value[k][i+j] += a-b
    keys = sorted(counts)
    simple = {tuple(k for k in keys if choose(rule,flag[k])=="figure17") for rule in RULES}
    best = {"table":(0,0,0,0), "single":(0,0,0,0)}
    selected = {"table":(), "single":()}
    for size in range(1,len(keys)+1):
        for switch in combinations(keys,size):
            d = [sum(value[k][i] for k in switch) for i in range(6)]
            if min(d[2:]) < 0:
                continue
            x,y = sum(d[::2]),sum(d[1::2])
            utility = min(x,y), x+y, -sum(counts[k] for k in switch), -len(switch)
            for family in (("table","single") if switch in simple else ("table",)):
                if utility > best[family] or (utility == best[family] and switch < selected[family]):
                    best[family] = utility
                    selected[family] = switch
    return selected


def run():
    panel = load(PANEL)["rows"]
    features = load(HERE/"FEATURES.json")
    complete = [r for r in panel if all(None not in score(r,c) for c in ("common","figure17"))]
    group = components(panel)
    folds = {g:fit_tables([r for r in complete if group[r["uid"]]!=g],features)
             for g in sorted(set(group.values()))}
    summary, paths = {}, {}
    for family in ("single","table"):
        policy = {u:("figure17" if signature(f) in folds[group[u]][family] else "common")
                  for u,f in features.items()}
        common = dict.fromkeys(policy,"common")
        by_stratum = {}
        for s in ("all","A","B","C"):
            sub = [r for r in complete if s=="all" or r["stratum"]==s]
            by_stratum[s] = totals(sub,policy)
        delta = {}
        for g in folds:
            sub = [r for r in complete if group[r["uid"]]==g]
            delta[g] = [x-y for x,y in zip(totals(sub,policy),totals(sub,common))][:2]
        summary[family] = dict(scores=by_stratum, bounds=bounds(panel,policy,common),
                               gain_both=sum(min(v)>0 for v in delta.values()),
                               loss_both=sum(max(v)<0 for v in delta.values()),
                               switched=sum(c=="figure17" for c in policy.values()),
                               components=delta)
        paths[family] = policy
    return dict(summary=summary,choices=paths,folds=folds,fit_on_all=fit_tables(complete,features))


if __name__ == "__main__":
    import json
    result = json.loads(json.dumps(run()))
    if sys.argv[1:]==["--write"]:
        write(HERE/"PROTECTED_RESULTS.json",result)
    else:
        assert load(HERE/"PROTECTED_RESULTS.json")==result
    for fam,stats in result["summary"].items():
        print(fam,{k:v for k,v in stats.items() if k!="components"})
