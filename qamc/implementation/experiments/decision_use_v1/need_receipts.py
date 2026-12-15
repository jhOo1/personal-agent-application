"""Offline verification of shared answers and extra calls after the first role/draft.

The public ledger contains counts and digests, never model text. For an uncapped policy
one can review after scope and compile only positive cases, since no outcome, compiler
link or other candidate is visible to the reviewer. The fixed write cap is an offline
comparison. Its computation uses both the reviewers and the verified links.
"""
import json
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import need_pairs as experiment
from need_budget import heldout, require

pool=experiment.pool
fill=experiment.b.fill


class Meter:
    def __init__(self,out):
        self.client=experiment.local_client(out)
        self.sent=set()
        self.total=Counter()

    def ask(self,slot,stage,req):
        # Replay only the journal's standard configuration, with the model substituted.
        c=self.client
        require(c.api is None and not (c.long or c.extend_gate or c.cap_final or c.last_stage),
                "Expected offline trial defaults")
        wire={k:v for k,v in req.items() if k not in ("stream","stream_options")}
        wire["model"]=fill.ACTIVE
        key=fill.sha([slot,wire])
        if key not in self.sent:
            self.sent.add(key)
            for retry in range(4):
                row=json.loads((c.cache/f"{key}-{retry}.json").read_bytes())
                require(row["key"]==key and row["slot"]==slot and row["original_wire"]==fill.sha(req),
                        "Call signature changed")
                self.total["attempts"]+=1
                if row["answer"]:
                    self.total["responses"]+=1
                    usage=row.get("usage") or {}
                    if usage.get("total_tokens") is not None:
                        self.total["tokens"]+=usage["total_tokens"]
                    else:
                        self.total["no_usage"]+=1
                    break
                if row["error"] not in ("HTTP 404","HTTP 500","HTTP 503","HTTP 502","HTTP 504",
                                         "TimeoutError","RemoteDisconnected","ConnectionResetError"):
                    break
        return c.ask(slot,stage,req)


def record(args):
    source=json.loads(args.pairs.read_bytes())
    checked=heldout(source)
    cases,metadata,jobs,inputs=experiment.prepare(args)
    require(source==experiment.report(args,cases,metadata,inputs), "Public and private scores differ")
    require(fill.ACTIVE=="qwen3.8-flash-next","Wrong writer")
    counts={}
    hashes={}
    for row in checked:
        k=row["key"]
        if k not in jobs:
            continue
        case,body,repair=jobs[k]
        receipt=pool.read(args.out/experiment.NAME,k,inputs[k])
        hashes[k]=receipt["answers"]
        require(hashes[k]["base"]==fill.sha(body["draft"]), "Different initial draft")
        require(len(set(hashes[k].values()))==len({(h,fill.sha(receipt["scores"][arm]))
                                                for arm,h in hashes[k].items()}),"Identical answer graded twice")
        if row["order"]!="BCA":
            continue
        screen=Meter(args.out)
        with patch.object(fill,"ACTIVE",pool.prior.gate.MODEL):
            result=pool.prior.screen(screen,pool.SCREEN+"/"+k,body)
        require(result["need"]==row["grade"],"Reviewer response mismatch")
        compiler=Meter(args.out)
        task,h=experiment.trial.assignment(*case[2:])
        reqs,reads=experiment.candidates(compiler,k,task,h,repair)
        require(reads==row["reads"] and set(reqs)==set(hashes[k])-{"base"}, "Different writer packet")
        writer=Meter(args.out)
        arm="existing" if row["linked"] else "optional"
        answer=experiment.trial.retry_writer(writer,experiment.NAME+"/"+k+"/writer/"+arm,
                                              "Write-exclusion",reqs[arm])
        require(fill.sha(answer)==hashes[k][arm],"Different selected answer")
        counts[k]=dict(screen=screen.total,compiler=compiler.total,write=writer.total)
    return dict(inputs=source["inputs"],answers=hashes,scope_counts=counts)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for field in ("root","out","assets","pairs","destination"):
        p.add_argument(field,type=Path)
    args=p.parse_args()
    audit=record(args)
    fill.save(args.destination,audit)
    print("Verified",len(audit["answers"]),"answer sets and",len(audit["scope_counts"]),"cost traces")
