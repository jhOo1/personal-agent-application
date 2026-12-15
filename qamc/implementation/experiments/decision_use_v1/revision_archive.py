"""Resolve the exact original answer and grade at each personal revision position offline."""
from collections import Counter
from pathlib import Path
from argparse import ArgumentParser
import json

import revision_run as frozen
import revision_results as stats
import referent_recovery_run as recovered
import target_run as target
import support_confirm as joined
import background
from confirmation_results import require
from paired_jobs import b, local_client, wire, restrict, write, VERSION, validated
from soft_recovery import retry_writer
from support_results import load


def origins():
    # Follow the same precedence as the panel reconstruction. No answer or score
    # is used to choose the generation source for a position.
    source = {}
    for item in load("screen")["persist_cases"]:
        for j in range(len(item["scores"]["checked"])):
            source[f"{item['i']:03d}-{j}"] = "initial"
    for item in load("reserved")["rows"]:
        for j,outcome in enumerate(item["outcomes"]):
            source[f"{item['i']:03d}-{j}"] = "repair" if outcome=="invalid_input" else "reserved"
    for k in load("background")["changes"]:
        source[k] = "background"
    for item in load("support")["changes"]:
        source[item["label"]] = "support"
    for item in load("support_comparison")["data"]["rows"]:
        for j in range(len(item["ratings"])):
            source[f"{item['i']:03d}-{j}"] = "comparison"
    for group in load("target")["groups"].values():
        for k in group["rows"]:
            source[k] = "assignment"
    delta = load("referent_recovery")
    resolved = stats.original.recovery.rebuild(delta)["rows"]
    for k,r in resolved.items():
        if r["scores"]:
            source[k] = "recovered" if k in delta["changes"] else "referent"
    return source


def retrieve(cache,folder,key,case,stage):
    prompt,view,history,_,ref = case
    request = wire(prompt,view,8192)

    def receipt(name,label=key):
        return json.loads((folder/name/(label+".json")).read_bytes())

    if stage=="initial":
        packets,_ = restrict(cache,key,view["assignment"],history)
        arm = next(a for a in ("scoped","bound") if packets[a]==view)
        require(prompt==background.original.base.WRITE,"Different first-stage prompt")
        answer = write(cache,key,packets,arm)
        if arm=="bound":
            r = receipt("binding")
        else:
            r = receipt("scores")
            r = dict(answer=r["answers"][arm],rating=r["ratings"][arm])
        name = VERSION
        saved,rating = r["answer"],r["rating"]
    else:
        if stage in ("comparison","repair","reserved"):
            name = {"comparison":joined.NAME,"repair":joined.prior.REPAIR,
                    "reserved":background.original.OUTPUT}[stage]
            slot = f"{name}/{key}/writer"
            r = receipt(name)
            saved,rating = r["answer"],r["rating"]
        elif stage=="support":
            name = joined.candidate.NAME
            slot = f"{name}/{key}/support"
            r = receipt(name)["support"]
            saved,rating = r["answer"],r["scores"]
        elif stage=="background":
            name = background.NAME
            slot = f"{name}/use-{key}/writer"
            r = receipt(name,"use-"+key)
            saved,rating = r["answer"],r["score"]
        elif stage=="assignment":
            name = target.NAME
            slot = f"{name}/{key}/writer"
            group = receipt(name,load("scope")["assignment"][key])
            r = group["rows"][key]
            a = target.policy.route(group["flags"]["direct"],r["role"])
            saved,rating = r["answers"][a],r["scores"][a]
        elif stage in ("recovered","referent"):
            name = recovered.strict.NAME
            slot = f"{name}/{key}"
            r = receipt(recovered.NAME if stage=="recovered" else name)["records"]["resolve"]
            require(r["writer"]==b.fill.sha(request),"Different writer")
            saved,rating = r["answer"],r["score"]
        else:
            raise ValueError("Unknown source")
        answer = retry_writer(cache,slot,"Write-exclusion",request)
    require(saved==b.fill.sha(answer),"Mismatched answer")
    grade = validated(cache,name+"/grade","PersistJudge",b.wires.judge_wire(ref,answer),
        lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    require(grade==rating,"Reconstructed grade changed")
    return answer,grade


def originals(args,roster,cases):
    cache = local_client(args.out)
    require(cache.api is None,"No live retrieval")
    panel = stats.panels(stats.discovery())[3]["archive"]
    source = origins()
    results = {}
    for key in sorted(roster):
        text,grade = retrieve(cache,args.out,key,cases[key],source[key])
        i,j = map(int,key.split("-"))
        require(grade==panel[i][j],"Not an archived candidate score")
        results[key] = text,grade
    print("Recovered",len(results),Counter(source[k] for k in results),
          b.fill.sha(results),flush=True)
    return results


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("root","out","assets"):
        parser.add_argument(field,type=Path)
    args = parser.parse_args()
    cases,roster = frozen.first.prepare(args)
    originals(args,roster,cases)
