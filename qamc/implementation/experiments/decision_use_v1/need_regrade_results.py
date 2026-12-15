"""Pair the independent judge by exact answer digest, without reusing outcomes for other interventions."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from need_budget import (INPUTS, RULES, require, validate_single, costs, heldout,
                         quota, policy, paired, single, breakdown, resample, DRAWS)
from support_results import load


def join(source, receipts, second):
    require(second["pairs"]==INPUTS and second["model"]=="deepseek-flash"
            and second["version"]=="61e0148b320f2f8bfd46af0d054f87d4b114a36b1a7d2946755b92a2cf76fd40"
            and second["inputs"]=="e6056763b03ec4fd7243b810f58294d033b6ca8827678a47d987a44f8c743507",
            "Wrong independent score ledger")
    rows=heldout(source)
    costs(source,receipts)
    require(set(receipts["answers"])==set(second["rows"]),"Incomplete coverage")
    for r in rows:
        if "base" not in r:
            continue
        key=r["key"]
        outputs=receipts["answers"][key]
        target=second["rows"][key]
        names=("base","existing" if r["linked"] else "optional")
        require(target["answers"]==dict(base=outputs["base"],rescue=outputs[names[1]]),
                "Wrong answer in comparison")
        values=target["scores"]
        require(set(values)=={"base","rescue"},"Wrong pair")
        for score in values.values():
            validate_single(score)
        if outputs[names[0]]==outputs[names[1]]:
            require(values["base"]==values["rescue"],"Unequal grade for identical answers")
        for field in ("optional","public","repair"):
            r.pop(field,None)
        r.update(values,existing=values["rescue" if r["linked"] else "base"])
    return rows


def readout(rows, draws=DRAWS):
    k=quota(rows)
    return dict(n=len(rows),k=k,by_need=breakdown(rows),
                full={m:single(rows,m) for m in ("original","rank","binary")},
                matched={m:policy(rows,m,k) for m in RULES},
                intervals=resample(rows,draws) if draws else {},
                paired={m:paired(rows,"binary",m,draws) for m in ("original","rank")})


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args=p.parse_args()
    rows=join(load("need_paired"),load("need_receipts"),load("need_deepseek"))
    result=readout(rows)
    print(result["by_need"])
    print(result["full"])
    print({m:s["delta"]["Macro"] for m,s in result["matched"].items()})
    print(result["intervals"],result["paired"])
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(result==json.loads(args.check.read_bytes()),"Changed readout")
