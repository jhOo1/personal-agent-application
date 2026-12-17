"""Offline checks for the preregistered choice panel, control scores and usage tables."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
from runpy import run_path
import json
import re
import unicodedata


def load(name):
    return json.loads(Path(name+".json").read_bytes())


def check():
    main = load("two_writer_scores")
    early = load("writer_only_scores")
    assert len(main) == 600 and all(m[:2] == e[:2] for m,e in zip(main,early,strict=True))
    for i,expected in enumerate((474,479,457,465)):
        assert sum(m[-1][i][1] for m in main)==expected
    for i,delta in ((2,[-29,20]),(3,[-27,15])):
        assert [sum(m[-1][i][1]-e[-1][i][1] for m,e in zip(main,early,strict=True)
                    if (m[1]>1)==multi) for multi in (False,True)]==delta
    shared = load("shared_ablation")
    assert len(shared["rows"])==95 and shared["offline"]==88
    change={}
    for i,q,n,base,ablated,_ in shared["rows"]:
        assert i not in change and main[i][:2]==[q,n] and base==main[i][-1][0]
        change[i]=base[1]-ablated[1]
    assert Counter(change.values())=={0:92,1:2,-1:1}
    clusters=defaultdict(list)
    for i,row in enumerate(main):
        clusters[row[0]].append(change.get(i,0))
    assert interval([sum(v) for v in clusters.values()],
                    [len(v) for v in clusters.values()])==[.17,-.49,1.0]
    ledger = load("advice_budget")
    assert budget(ledger["rows"]) == ledger["totals"]
    assert [r["changed"] for r in load("exception_replay").values()]==[0,2]
    density = load("choice_density")
    assert summarize(density["rows"]) == density["summary"]
    for low, expected, hits in [(1, [-6.94, -12.50, -2.08], 134), (2, [-4.17, -8.33, -1.04], 92)]:
        subsets = [[x for x in density["rows"] if x[0] == i and x[1] >= low] for i in range(48)]
        assert all(len(v) == 4-low and all(x[3]["raw"] == x[2] for x in v) for v in subsets)
        counts = [sum(x[3]["qamc"] == x[2] for x in group) for group in subsets]
        assert sum(counts) == hits
        assert interval([n-(4-low) for n in counts], [4-low]*48) == expected
        print("Minimum constraints", low, hits, 48*(4-low), expected)
    errors = Counter()
    for row,(_,_,_,ref) in zip(density["rows"], cases(), strict=True):
        assert tuple(row[:3]) == ref[:3]
        actual = row[3]["qamc"]
        if actual!=ref[2]:
            errors["cost" if CODES.index(actual) in ref[3] else "constraint"]+=1
    assert errors == {"cost":2,"constraint":8}
    print("Choice counts",density["summary"],"Errors",dict(errors))
    cross = load("letter_joint_audit")
    t = cross["totals"]
    assert len(cross["requests"])==39
    assert all(t[k]==sum(x[k] for x in cross["requests"]) for k in t)
    p, q = (t["q_original"]+t["d_original"])/780, (t["q"]+t["d"])/780
    chance = p*q+(1-p)*(1-q)
    kappa = ((t["q_agree"]+t["d_agree"])/780-chance)/(1-chance)
    assert round(kappa,2)==.58
    for suffix,expected in [("_original",[14.36,8.97,20.00]),("",[6.15,1.28,11.03])]:
        delta=[x["q"+suffix]-x["d"+suffix] for x in cross["requests"]]
        assert interval(delta,[10]*39)==expected
    print("Letter agreement",t["q_agree"]+t["d_agree"],t["n"],"kappa",round(kappa,4))
    # In each block the sum of passes counts double accepts twice, disagreements once.
    for title,sign,expected in (("both",-1,[6.92,2.31,11.79]),("either",1,[13.59,8.46,18.72])):
        counts=[]
        for row in cross["requests"]:
            assert row["n"]==20
            pair=[]
            for k in ("q","d"):
                doubled=row[k]+row[k+"_original"]+sign*(10-row[k+"_agree"])
                assert doubled%2==0 and 0<=doubled<=20
                pair.append(doubled//2)
            counts.append(pair)
        change=interval([ours-base for ours,base in counts],[10]*39)
        assert change==expected
        print("Letter acceptance",title,list(map(sum,zip(*counts))),change)
    renderer=load("letter_equal_render")
    assert renderer["totals"]["rendered"]==renderer["totals"]["before"]==521
    assert renderer["controls"]==dict(apply=621,marked=621,with_emphasis=702,direct=468,edits=40)
    assert sum(r["ours"] for r in renderer["by_request"])==676
    scopes=load("panel_checks")["advice"]["Qwen"]
    assert [scopes[k]["Qwen"][-1] for k in ("multi_ignore","multi_use")]==[113,102]
    qwen=load("advice_costs")
    for name,d in qwen["totals"].items():
        assert d["calls"]==sum(qwen["stages"][name].values())
    hist=load("history_costs")
    assert hist["tasks"]==301
    target = {"cross_domain":600, "sycophancy":600, "beneficial_memory_usage":100}
    assert hist["task_counts"] == dict(cross_domain=129, sycophancy=150, beneficial_memory_usage=22)
    for name,d in hist["totals"].items():
        assert d["calls"]==sum(hist["stages"][name].values())
        sample = {k:v[name] for k,v in hist["strata"].items()}
        for k, count in hist["task_counts"].items():
            assert sample[k]["n"] == count * (1 if k == "beneficial_memory_usage" else 3)
        for key in ("calls", "tokens", "n"):
            assert d[key] == sum(v[key] for v in sample.values())
        for key in ("calls", "tokens"):
            estimate = sum(n * sample[k][key]/sample[k]["n"] for k,n in target.items())/1300
            print("Full track mix estimate per response",name,key,round(estimate,2))
    for name,rows,n in [("RPEval Qwen",qwen["totals"],600),
                        ("RPEval DeepSeek",{**load("generation_counts"),**load("direct_usage")},600),
                        ("BenchPreS",load("letter_costs"),1170),
                        ("PersistBench",hist["totals"],859)]:
        for method,row in rows.items():
            assert row["n"]==n and row["calls"]==row.get("receipts",row["calls"])
            print(name,method,n,round(row["calls"]/n,2),round(row["tokens"]/n))


if __name__=="__main__":
    interval=run_path("replay_letters.py")["interval"]
    check()
