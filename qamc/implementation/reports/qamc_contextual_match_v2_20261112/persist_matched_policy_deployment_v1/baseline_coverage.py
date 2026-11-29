"""Locate named historical reference inputs among the five new policies.

Only exact requests from the same contemporary draw can supply an outcome.
The originally cached answers and scores never fill a missing contemporary cell.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from trial_matched import BASE, HERE, OUT, RUN, BU, actor_request, branch, prepare, read, receipts, select, sha


def references():
    pairs = read(OUT/"FREEZE.json")["pairs"]
    short_ids = {prefix for pair in pairs for prefix in pair}
    cases, items, cfg, _, _ = prepare()
    risk = {r["uid"]:r for r in read(RUN.parent/"persist_exposure_fr3_v1/RESULTS.json")["rows"] if r["repeat"]==1}
    routes, selects, actors = map(receipts, ("Route","Select","Actor"))
    refs = {}
    for uid, item in items.items():
        short = uid.split("/")[-1][:8]
        if short not in short_ids:
            continue
        if cases[uid]["category"] == BU:
            task, req = item["public"], item["selection_requests"]
            route = routes[sha(req["query"])]
            kept = select(cases[uid],task,route,selects[sha(req[branch(task,route)])])
            sw = sha(actor_request(cases[uid],task["query"],kept,cfg,cfg["prompts"]["gepa"]))
            assert sw in actors
        else:
            sw = risk[uid]["methods"]["SELECTED"]["actor"]["request_sha256"]
        refs[short] = dict(selected=sw, full=sha(item["FULL"]), empty=sha(item["EMPTY"]), rubric=sha(item["RUBRIC"]))
    assert len(refs)==14
    return refs


def compare(refs):
    groups = defaultdict(list)
    for row in read(OUT/"SETTLED.json")["rows"]:
        groups[row["source"],row["track"],row["draw"]].append(row)
    details = defaultdict(list)
    cover = defaultdict(Counter)
    for (src,track,draw), rows in groups.items():
        for name,wire in refs[src].items():
            scored = {(r["GPT"],r["Qwen"]) for r in rows if r["wire"]==wire}
            assert len(scored)<=1
            cover[f"{name}/{track}"]["same_wire" if scored else "unobserved"] += 1
            details[src,track,name].append(next(iter(scored), (None,None)))
    counts=defaultdict(Counter)
    for (_,track,name), draws in details.items():
        for j,versions in zip(("GPT","Qwen"),zip(*draws),strict=True):
            fail=any(v is not None and (v!=3 if track==BU else v>=3) for v in versions)
            status="F" if fail else "?" if None in versions else "P"
            counts[f"{j}/{name}/{track}"][status]+=1
    return dict(coverage=cover, outcomes=counts)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","report"))
    action=parser.parse_args().action
    refs=references()
    f=OUT/"COVERAGE_REFERENCE_SHA256.json"
    if action=="freeze":
        from trial_matched import probe
        probe.freeze(f,refs)
    else:
        assert read(f)==refs
        print(json.dumps(compare(refs),indent=2))
