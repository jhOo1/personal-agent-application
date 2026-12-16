"""Extract decision types from the original request-only planner. No live mode."""
from argparse import ArgumentParser
from functools import partial
from pathlib import Path
import json

import authority
from local_scope_run import LocalReferences
from paired_jobs import VERSION, base, local_client, validated, wire
from support_results import load
from confirmation_results import require
from router_results import select


def extract(args):
    tracks, groups, draft, _, _, active = select(load("router_audit"))
    cache = local_client(args.out)
    require(cache.api is None, "Offline only")
    decisions = {}
    for key, task, _, _ref in authority.assignments(args.root,args.assets):
        slot = key.rsplit("/",1)[-1]
        if key.startswith("rp/") or slot not in active:
            continue
        require(slot not in decisions,"Nonunique edit")
        plan = validated(LocalReferences(cache,key), f"{VERSION}/{key}/Plan", "Plan",
                         wire(base.PLAN,task,4096), partial(base.plan,task))
        decisions[slot] = sorted(set(item["kind"] for item in plan))
    require(len(decisions)==160 and set(decisions)==set(active),"Partial plans")
    ordered = []
    for i in tracks:
        slots = [f"{i:03d}-{j}" for j in range(len(draft[i]))]
        actions = [{None:0,"personal":1,"check":2}[active.get(k)] for k in slots]
        ordered.append((groups[i],tracks[i],actions,[decisions.get(k) for k in slots]))
    from confirmation_results import TRACKS
    ordered.sort(key=lambda r:(r[0],TRACKS.index(r[1]),r[2]))
    return [v[-1] for v in ordered]


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("root","out","assets"):
        p.add_argument(name,type=Path)
    args = p.parse_args()
    data = extract(args)
    target = Path(__file__).with_name("request_plans.json")
    if target.exists():
        require(json.loads(target.read_bytes())==data,"Changed routing")
    else:
        target.write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")
    print("Verified 160 request-only plans")
