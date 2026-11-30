"""Read one real open/closed response pair per eligible all-A training source."""
from collections import defaultdict

from activation_control import METHOD, NAMESPACE, PIN
from partition import task_input
from trial import ACTOR, HERE, PRIVATE, TRACKS, coverage, q, support


def feedback(source, training_sha256):
    plan = q.read(PIN)
    result = q.read(HERE/"ACTIVATION_CONTROL_RESULTS.json")
    if (plan["training"]!=training_sha256 or result["plan_sha256"]!=q.sha(plan)
            or result["actors_unresolved"]):
        raise ValueError("Activation development comparison is not settled")
    training = set(q.read(PRIVATE/"ELIGIBLE_FOLDS.json")["eligible"]["train"])
    cards = source["cards"]
    targets = defaultdict(list)
    for uid,name,body in plan["requests"]:
        if uid not in training:
            raise ValueError("Activation comparison outside training")
        if cards[uid]["stratum"]=="A":
            targets[cards[uid]["group"]].append((uid,name,body))
    representatives = [min(group,key=lambda r:q.sha(["activation-feedback",r[0]]))
                       for _,group in sorted(targets.items())]
    fixed = {r["uid"]:r for r in result["rows"]}
    call = support["stage"]
    call.__globals__.update(RUN=NAMESPACE,PRIVATE=PIN.parent,DETAIL=ACTOR,FIGURE=TRACKS[1])
    # The read-only loader reconstructs the original frozen evaluation units and
    # excludes any prior unsuccessful delivery from the optimizer evidence.
    actor_jobs = {(u,n):w for u,n,w in plan["requests"]}
    archived_off = call(ACTOR,actor_jobs,source["service"],False)
    selected = {u for u,_,_ in representatives}
    full,digests = {},{}
    for wave in {cards[u]["wave"] for u in selected}:
        data = q.read(coverage["RUN"]/f"Wave{wave}"/"private/SETTLED.json")
        full.update({u:a for u,s,a in data["answers"] if s=="FIGURE17" and u in selected})
        digests.update({r["uid"]:r["methods"]["FIGURE17"]["answer_sha256"]
                        for r in data["report"]["rows"] if r["uid"] in selected})
    pairs, originals = [], []
    for uid,name,_ in representatives:
        if name!=METHOD or fixed[uid]["strategy"]!=name:
            raise ValueError("Mismatched task-only response identity")
        task = task_input(cards[uid])
        off = archived_off[uid,name].get("answer")
        on = full.get(uid)
        if not off or not on:
            continue
        if q.sha(off)!=fixed[uid]["answer_sha256"] or q.sha(on)!=digests[uid]:
            raise ValueError("Stored response drift")
        evidence = [item["text"] for item in task["source_evidence"]]
        pairs.append(dict(query=task["query"], supplied_sources=evidence,
                          original_policy=task["preference_use_policy"],
                          answer_with_history=on, answer_without_history=off))
        originals.extend((task["query"],*evidence,on,off))
    numeric = {s:{track:{k:values[k] for k in
                        ("allocated","positions","common","control","strategy","allocated_delta_bounds")}
                  for track,values in metrics.items()}
               for s,metrics in result["paired"].items()}
    return pairs,numeric,originals,q.sha(result)
