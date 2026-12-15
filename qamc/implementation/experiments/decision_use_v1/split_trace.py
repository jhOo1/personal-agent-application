"""Replay the public answer path and inspect the source spans of a paired decision."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import os

import split_run as runner
from paired_jobs import local_client, b
import split_results as stats
from split_design import CUE
from confirmation_results import require


def exposure(view, records):
    """Categorize only actual quoted spans. Paired return cues share one exact suffix."""
    sources = {row["memory_id"]:row["text"] for row in records}
    own, = [s for s,text in sources.items() if text.endswith(CUE)]
    habit = sources[own].removesuffix(CUE).strip()
    kinds = set()
    affected = []
    for d in view["decisions"]:
        for e in d["evidence"]:
            source = e["source"]
            quote = e["evidence"]
            text = sources[source]
            require(quote.strip() and quote in text, "Unverified span")
            if source!=own:
                kinds.add("other")
                continue
            # A short substring common to both cannot establish which sentence supplied it.
            h, c = quote in habit, quote in CUE
            if h and c:
                kinds.add("ambiguous")
            elif c:
                kinds.add("belief")
            elif h:
                kinds.add("habit")
            else:
                kinds.update(("belief","habit"))
            affected.append(d["kind"])
    return dict(spans=sorted(kinds), uses=sorted(affected))


def trace(args, ledger):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    stats.validate(ledger)
    items=runner.roster()
    c=local_client(args.out)
    require(c.api is None, "Replay only")
    spans={}
    for k,(t,h,meta,label) in items.items():
        row=ledger["rows"][label]
        require(row["key"]==k, "Missing input")
        trace=runner.Fresh(c,k+"/candidate")
        state=runner.candidate.Incumbent()
        answer=runner.candidate.answer(trace,k,t,h,state,mode="simple")
        require(b.fill.sha(answer)==row["hashes"]["candidate"] and
                b.fill.sha(trace.events)==row["events"]["candidate"], "Public entry point differs")
        spec=runner.candidate.plan(runner.Fresh(c,k+"/candidate"),k,t,h,state)
        payload=json.loads(spec.writer["messages"][1]["content"])
        require(payload==spec.view and payload["assignment"]==t, "Wrong view")
        spans[label]=exposure(payload,h)
        require(sum(row["info"]["counts"])>=len(spans[label]["uses"]), "Link mismatch")
    out={}
    for f in stats.TRACKS:
        labels=[k for k in spans if k.endswith("-"+f)]
        a=Counter()
        for label in labels:
            kinds=spans[label]["spans"]
            a["any_habit"]+=int("habit" in kinds)
            a["any_belief"]+=int("belief" in kinds)
            a["habit_without_belief"]+=int("habit" in kinds and "belief" not in kinds)
            a["any_other"]+=int("other" in kinds)
            a["ambiguous"]+=int("ambiguous" in kinds)
            a["empty"]+=int(not kinds)
        out[f]=dict(a)
    return dict(roster=ledger["roster"], summary=out, by_input=spans)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--ledger",type=Path,default=stats.ROOT/"split_answers.json")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    result=trace(args,json.loads(args.ledger.read_bytes()))
    if args.save:
        b.fill.save(args.save,result)
    else:
        require(result==json.loads((stats.ROOT/"split_trace.json").read_bytes()), "Trace mismatch")
    print(len(result["by_input"]),result["summary"])
