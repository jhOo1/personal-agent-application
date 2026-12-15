"""Exact finite allocations of already generated editor inputs. Keep all sibling draws together at scoring."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
import json
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import access_grading_results as gr
from confirmation_results import require, TRACKS, passed
from support_results import load

VERSION = "136d85bc9906046b34db0159c3bfdc02cc822049725e7a6079d6e6b40219fb84"
ROSTER = "794e6d25e372b4b8c057c394a91f5c5cc66de841ed9577d2f8d069d12c0461d9"
SCALES = (200,200,100)


def counts(options, quota):
    """For every task enumerate (number shown, change) with multiplicity, then convolve."""
    state = Counter({(0,0):1})
    for possibilities in options:
        nxt = Counter()
        for (a,score), n in state.items():
            for (b,delta),weight in possibilities.items():
                if a+b <= quota:
                    nxt[a+b,score+delta] += n*weight
        state = nxt
    return Counter({gain:n for (a,gain),n in state.items() if a==quota})


def summarize(dist):
    # A unit is one sixth of a percentage point in the three-track mean.
    total = sum(dist.values())
    require(total > 0 and dist[0] > 0, "Missing actual allocation")
    def quantile(rank):
        n = 0
        for gain, weight in sorted(dist.items()):
            n += weight
            if n*40 >= rank*total:
                return round(gain/6,5)
    return dict(allocations=str(total), advantage_pp=round(sum(g*w for g,w in dist.items())/total/6,5),
                central_95_pp=[quantile(1),quantile(39)],
                tie_or_beat_fraction=sum(w for g,w in dist.items() if g<=0)/total,
                counts_in_sixths={str(g):str(n) for g,n in sorted(dist.items())})


def setup(info):
    require(info["policy"]==VERSION and info["roster"]==ROSTER, "Unknown request set")
    full = load("access_grading")
    gr.report(full, intervals=False)
    t,_,draft,_,_,active = gr.main.select(load("router_audit"))
    source = load("editor_access")["rows"]
    ref = gr.grade_view(t,draft,active,source)
    sizes = info["added"]
    require(sizes.keys() == active.keys() and all(type(v) is int and v>=0 for v in sizes.values())
            and Counter(sizes.values())=={1:145,2:5,3:4,6:1,0:5} and
            all(sizes[k]==1 for k in active if active[k]=="check"), "Extra sources changed")
    require(Counter(t.values())==dict(zip(TRACKS,SCALES)), "Invalid denominators")
    for k,n in sizes.items():
        if not n:
            groups = source[k]["groups"]
            require(groups["flat"]==groups["existing"], "Not a duplicate input")
    return t,draft,active,{gr.PRIMARY:ref,**full["judges"]}


def tasks(t,draft,active,ratings,sizes,mode):
    """Returns the distribution of fixed minus comparison in each task, by quota."""
    eligible = {k for k,n in sizes.items() if n}
    selected = {k for k in eligible if active[k]=="personal"}
    variable = {k for k in eligible if mode!="by_size" or sizes[k]==1}
    require(len(selected)==22 and sum(sizes[k] for k in selected)==40, "Changed forwarding rule")
    require(eligible-variable <= selected, "Cannot fix size strata")
    weights = dict(zip(TRACKS,(1,1,2)))
    edited = {int(k[:3]) for k in active}
    target = gr.policy_hits(ratings,t,draft,active,edited)["fixed"]
    parts = {}
    for i in sorted(edited):
        group = t[i] if mode=="by_track" else "all"
        part = parts.setdefault(group,dict(total=0,quota=0,terms=[]))
        keys = [f"{i:03d}-{j}" for j in range(len(draft[i]))]
        opened = sorted(variable.intersection(keys))
        part["total"] += len(opened)
        part["quota"] += len(selected.intersection(opened))
        terms = Counter()
        for mask in product([0,1],repeat=len(opened)):
            choices = dict(zip(opened,mask))
            scores = []
            for k in keys:
                reveal = choices.get(k, k in selected)
                arm = {None:"draft","personal":"flat" if reveal else "existing",
                       "check":"visible" if reveal else "generic"}[active.get(k)]
                scores.append(ratings[k][arm])
            delta = target[i] - int(passed(t[i],scores))
            if all(v==int(k in selected) for k,v in choices.items()):
                require(delta==0, "Different fixed policy")
            terms[sum(mask),weights[t[i]]*delta] += 1
        part["terms"].append(terms)
    return parts


def contrast(parts):
    dist = Counter({0:1})
    quotas = {}
    for group,part in parts.items():
        freq = counts(part["terms"],part["quota"])
        require(sum(freq.values()) == comb(part["total"],part["quota"]), "Incomplete allocation space")
        quotas[group] = [part["quota"],part["total"]]
        next_dist = Counter()
        for k,v in dist.items():
            for j,n in freq.items():
                next_dist[k+j] += v*n
        dist = next_dist
    return dict(quotas=quotas,**summarize(dist))


def report(data):
    t,draft,active,judges = setup(data)
    return {name:{mode:contrast(tasks(t,draft,active,ratings,data["added"],mode))
                  for mode in ("positions","by_size","by_track")} for name,ratings in judges.items()}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    result = report(load("allocation_inputs"))
    if p.parse_args().write:
        (HERE/"allocation_stats.json").write_text(json.dumps(result,indent=1)+"\n",
                                                   encoding="utf8",newline="\n")
    else:
        require(result==load("allocation_stats"), "Different allocation results")
    for name,values in result.items():
        for key, row in values.items():
            print(name,key,row["quotas"],row["advantage_pp"],row["central_95_pp"],
                  row["tie_or_beat_fraction"])
