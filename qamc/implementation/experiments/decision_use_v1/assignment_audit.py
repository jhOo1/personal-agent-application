"""Count assignment opportunities from immutable writer requests, offline only."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
import os
from pathlib import Path

import unified as u
import unified_run as run
import unified_grading_results as advice
import veto_panel
from paired_jobs import b,local_client,wire
from qamc import decision_use
from assignment_links import audit
from confirmation_results import require
from support_results import load


def summarize(rows):
    labels = list(rows[0][0])
    def describe(subset):
        return dict(inputs=len(subset),tasks=len({t for r,t,g in subset}),
                    clusters=len({g for r,t,g in subset}))
    return dict(all=describe(rows), **{k:describe([x for x in rows if x[0][k]]) for k in labels})


def collect(root, out, assets):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(root/"token-cache")
    cache = local_client(out)
    require(cache.api is None,"Expected offline cache")
    roster,_,route = advice.recover()
    questions = {r["label"]:r["question"] for r in roster if route.get(r["label"])=="general"}
    tracks,groups,_,_ = veto_panel.test.panels(load("commission"))
    results = defaultdict(list)
    seen = set()
    exposure = load("exposure")
    for key,task,h,ref in u.checks.authority.assignments(root,assets):
        require(key not in seen,"Duplicate writer")
        seen.add(key)
        if key.startswith("rp/"):
            k = key[3:]
            prompt,view = u.general(run.Scope(cache,cache),k,task,h)
            receipt = json.loads((out/run.NAME/(k+".json")).read_bytes())
            require(b.fill.sha(wire(prompt,view,8192))==receipt["request"],"Changed advice input")
            results["advice"].append((audit(view,decision_use.ALLOWED), k, questions[k]))
        else:
            prompt,view = u.general(cache,key,task,h)
            require(wire(prompt,view,8192)==wire(*u.checks.replay_input(cache,key,task,h),8192),
                    "Changed persistence input")
            slot = key.split("/")[-1]
            i = int(slot.split("-")[0])
            flags = audit(view,decision_use.ALLOWED)
            require(tracks[i]==ref["track"] and flags["visible"]==(exposure[slot]=="records"),
                    "Changed evidence")
            row = (flags,i,groups[i])
            results["persistence"].append(row)
            results[tracks[i]].append(row)
    require(len(results["advice"])==len(questions)==52 and len(results["persistence"])==1246,
            "Wrong roster")
    return {k:summarize(v) for k,v in sorted(results.items())}


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for arg in ("root","out","assets"):
        p.add_argument(arg,type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = collect(args.root,args.out,args.assets)
    if args.save:
        b.fill.save(args.save,stats)
    else:
        require(stats==load("assignment_counts"),"Different assignments")
    for k,v in stats.items():
        print(k,v["all"],v["two_each"],v["swappable"],v["distinct_source_swap"])
