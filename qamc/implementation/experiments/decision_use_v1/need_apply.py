"""Optional advice extension. Screen an eligible draft before compiling any new writer input.

Run with ROOT OUT ASSETS to replay against the immutable journal. No provider is opened.
The caller supplies an already routed advice case and its original single-record draft.
"""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch

import need_gate
import need_pairs as paired
from need_budget import heldout, action, require
from support_results import load
from qamc import preference_priority


def revise(task,history,initial_action,order,draft,assess,compile_inputs,write):
    if not preference_priority.should_read(initial_action,order,len(history)):
        return draft,"keep"
    # The assessment sees only the three public fields. The compiler does not see
    # the grade, quotes, assessment or draft. It starts again from the request.
    grade=assess(need_gate.payload(task,history,draft))
    if grade is None:
        return draft,"keep"
    if type(grade) is not int or grade not in (0,1,2):
        raise ValueError("Invalid assessment")
    if grade<1:
        return draft,"keep"
    candidates=compile_inputs(task,history)
    arm="existing" if "existing" in candidates else "optional"
    return write(arm,candidates[arm]),arm


def replay(args):
    ledger=load("need_paired")
    rows=heldout(ledger)
    cases,data,jobs=paired.pool.inputs(args)
    receipts=load("need_receipts")
    client=paired.local_client(args.out)
    counts={"reviews":0,"compiled":0,"rewritten":0}
    for r in rows:
        key=r["key"]
        if key not in data:
            require(r["order"] is None,"Absent draft")
            continue
        order,body=data[key]
        t,h=paired.trial.assignment(*cases[key][2:])

        def assess(inputs):
            counts["reviews"]+=1
            with patch.object(paired.b.fill,"ACTIVE",need_gate.MODEL):
                review=paired.pool.prior.screen(client,paired.pool.SCREEN+"/"+key,inputs)
            require(r["grade"]==review["need"],"Changed grade")
            return review["need"]

        def compile_inputs(task,history):
            counts["compiled"]+=1
            requests,_=paired.candidates(client,key,task,history,None)
            return requests

        def write(arm,req):
            counts["rewritten"]+=1
            return paired.trial.retry_writer(client,paired.NAME+"/"+key+"/writer/"+arm,"Write-exclusion",req)

        answer,arm=revise(t,h,"NATIVE_EMPTY",order,body["draft"],assess,compile_inputs,write)
        if action(r,"binary"):
            require(arm==("existing" if r["linked"] else "optional") and
                    paired.b.fill.sha(answer)==receipts["answers"][key][arm], "Unexpected rewrite")
        else:
            require(arm=="keep" and answer==body["draft"],"Unexpected change")
    require(counts==dict(reviews=14,compiled=9,rewritten=9),"Incorrect execution path")
    print("Verified the scope-first execution order",counts)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for f in ("root","out","assets"):
        p.add_argument(f,type=Path)
    replay(p.parse_args())
