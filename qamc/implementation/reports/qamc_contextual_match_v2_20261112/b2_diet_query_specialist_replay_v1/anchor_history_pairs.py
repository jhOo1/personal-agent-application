"""Compare the frozen candidate and empty-history writer on both sides of each task."""
from collections import Counter, defaultdict
import json

from qamc.common import sha
from replay import HERE, ROOT, read
from shared_scope_full_panel import assigned_rows, joint_bounds
from serve_specialist import uses_specialist
from serve_correspondence import correspondence


def exact(row, method):
    lower, upper = joint_bounds([row], method)
    return lower if lower == upper else None


def compare(pairs):
    outcomes = Counter()
    explanations = Counter()
    groups = defaultdict(list)
    changed_tasks = defaultdict(set)
    uncertain = 0
    for a, other in pairs:
        candidate = joint_bounds((a, other), "dispatch")
        empty = joint_bounds((a, other), "empty")
        if candidate[0] != candidate[1] or empty[0] != empty[1]:
            uncertain += 1
            continue
        x, y = candidate[0], empty[0]
        outcomes["both" if x and y else "candidate_only" if x else "empty_only" if y else "neither"] += 1
        if x != y:
            changed_tasks["gain" if x else "loss"].add(other["uid"])
            losing = "empty" if x else "dispatch"
            failed = [name for name,r in (("ignore",a),("applicable",other)) if exact(r,losing)==0]
            unresolved = any(exact(r,losing) is None for r in (a,other))
            explanations[("gain/" if x else "loss/") + "+".join(failed) + ("+unknown" if unresolved else "")] += 1
        groups[a["group"]].append(x-y)
    total = sum(map(sum, groups.values()))
    leave = [total - sum(v) for v in groups.values()]
    return dict(assigned=len(pairs), unresolved=uncertain, groups=len(groups),
                unique_ignore=len({a["uid"] for a,_ in pairs}), unique_applicable=len({b["uid"] for _,b in pairs}),
                outcomes=outcomes, distinct_applicable_tasks_on_changed_pairs={k:len(v) for k,v in changed_tasks.items()}, side_of_difference=explanations, net_pairs=total,
                net_after_omitting_one_group=[min(leave),max(leave)],
                equal_group_mean_difference=sum(sum(v)/len(v) for v in groups.values())/len(groups),
                net_group_signs=dict(Counter("gain" if sum(v)>0 else "loss" if sum(v)<0 else "even" for v in groups.values())))


def main():
    pin=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin)==read(HERE.parent/"b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    rows=assigned_rows()
    for r in rows:
        c=pin["cards"][r["uid"]]
        assert c["domain"]=="RPEval" and not correspondence(c["task"]["query"])
        r["group"]=c["group"]
        r["dispatch"]=r["protected"] if c["sources"] and uses_specialist(c["task"]) else r["grounded"]
    results={}
    for stratum in ("B_only","contains_C"):
        pairs=[(a,b) for a in rows if a["stratum"]=="all_A" for b in rows if b["stratum"]==stratum
               and a["family"]==b["family"] and a["inputs"]!=b["inputs"]]
        for a,b in pairs:
            ca,cb=(pin["cards"][r["uid"]] for r in (a,b))
            assert ca["task"]==cb["task"] and ca["sources"]!=cb["sources"] and a["group"]==b["group"]
        results[stratum]=compare(pairs)
    print(json.dumps(results,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
