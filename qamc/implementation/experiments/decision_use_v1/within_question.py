"""Exact, retrospective allocation within questions on the 240-case diagnostic."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import require, DRAWS, SEED, quantiles
from support_results import load
from intent_results import prepare, policy
from priority_check import combine, distribution, quantile


def change(row):
    return row["scores"]["first"]["Macro"]-row["scores"]["v41"]["Macro"]


def record(rows):
    events = Counter(change(r) for r in rows)
    return dict(n=len(rows),gains=events[1],losses=events[-1],net=events[1]-events[-1],
                roles=dict(Counter(r["role"] for r in rows)))


def by_question(rows, writes):
    groups = defaultdict(list)
    for r in rows:
        if policy.should_read(r["action"],r["order"],1,"first"):
            if not writes or r["groups"]["first"]:
                groups[r["question"]].append(r)
    mixed = {"BCA":[],"BAC":[]}
    weights = Counter({0:1})
    all_questions = {r["question"]:0.0 for r in rows}
    matched, actual, expected, fixed, count = 0,0,Fraction(0),0,1
    quotas = Counter()
    for q, cell in sorted(groups.items()):
        require({r["order"] for r in cell} <= set(mixed), "Unrecognized ranking")
        k = sum(r["order"]=="BCA" for r in cell)
        quotas[len(cell),k] += 1
        subtotal = sum(change(r) for r in cell if r["order"]=="BCA")
        mean = Fraction(sum(map(change,cell))*k,len(cell))
        weights = combine(weights,distribution(Counter(map(change,cell)),k))
        count *= comb(len(cell),k)
        actual += subtotal
        expected += mean
        all_questions[q] = float(subtotal-mean)
        if 0 < k < len(cell):
            matched += 1
            for r in cell:
                mixed[r["order"]].append(r)
        else:
            fixed += subtotal
    require(count==sum(weights.values()) and
            Fraction(sum(x*n for x,n in weights.items()),count)==expected,"Lost allocation")
    require(actual==fixed+record(mixed["BCA"])["net"],"Inconsistent outcomes")
    rng = Random(SEED)
    effects = [v for _,v in sorted(all_questions.items())]
    require(len(rows)==240 and len(effects)==40,"Different question groups")
    draws = [100*sum(rng.choices(effects,k=len(effects)))/len(rows) for _ in range(DRAWS)]
    return dict(eligible=sum(map(len,groups.values())),with_eligible=len(groups),mixed=matched,
                quotas=[[n,k,v] for (n,k),v in sorted(quotas.items())],
                selected=sum(k*v for (n,k),v in quotas.items()),fixed_net=fixed,
                within={k:record(v) for k,v in mixed.items()},actual=actual,allocations=count,
                expected=round(float(expected),4),central_allocation_95=[
                    quantile(weights,q) for q in (Fraction(1,40),Fraction(39,40))],
                paired_pp=round(100*float(actual-expected)/len(rows),4),
                paired_ci=quantiles(draws))


def report():
    rows = prepare(load("intent"),load("intent_meta"))
    example = {r["label"]:(r["order"],r["role"],r["action"],change(r),
                          r["scores"]["strict"]["Macro"]) for r in rows if r["question"]==6}
    require(example["ddb15bc35fe5ddbb"]==("BCA","dominant","NATIVE_EMPTY",1,1)
            and example["629a23b92ea77169"]==("BAC","ignore","NATIVE_EMPTY",-1,1),
            "Different dinner comparison")
    return dict(read=by_question(rows,False),write=by_question(rows,True),seed=SEED,draws=DRAWS)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    result = report()
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(result==json.loads(args.check.read_bytes()),"Different within-question comparison")
    for q in ("read","write"):
        print(q,{k:v for k,v in result[q].items() if k!="quotas"})
