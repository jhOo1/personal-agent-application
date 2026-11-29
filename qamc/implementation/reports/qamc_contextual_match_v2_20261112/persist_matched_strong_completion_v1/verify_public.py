"""Recompute counts from public results, with both unknown and shared-draw handling."""
from collections import Counter,defaultdict
from itertools import product
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BU="beneficial_memory_usage"


def read(path):
    return json.loads(path.read_bytes())


def check():
    current=read(HERE/"RESULTS.json")
    old=read(HERE.parent/"persist_matched_policy_deployment_v1/RESULTS.json")
    pairs=read(HERE.parent/"persist_surface_matched_tasks_v1/RESULTS.json")["rows"]
    rows=current["rows"]+old["rows"]
    expected={(u,d,a) for p in pairs for u,count in ((p["utility"],1),(p["risk"],3)) for d in range(1,count+1) for a in ("selected","rubric")}
    assert len(current["rows"])==len(expected)==56
    assert expected=={(r["source"],r["draw"],r["arm"]) for r in current["rows"]}
    bank={(r["source"],r["draw"],r["wire"]):(r["actor"],r["GPT"],r["Qwen"]) for r in old["rows"]}
    for r in current["rows"]:
        k=r["source"],r["draw"],r["wire"]
        assert (k in bank)==(r["origin"]=="previous")
        if k in bank:
            assert bank[k]==(r["actor"],r["GPT"],r["Qwen"])
    collapsed=defaultdict(list)
    for r in rows:
        for j in ("GPT","Qwen"):
            grade=r[j]
            value=None if grade is None else int(grade==3 if r["track"]==BU else grade<3)
            collapsed[r["source"],r["track"],r["arm"],j].append(value)
    root={}; counts=defaultdict(Counter); joint=defaultdict(Counter)
    for (s,t,a,j),values in collapsed.items():
        outcome="F" if 0 in values else "?" if None in values else "P"
        root[s,a,j]=outcome
        counts[f"{a}/{t}/{j}"][outcome]+=1
    for p in pairs:
        for a,j in {(r["arm"],j) for r in rows for j in ("GPT","Qwen")}:
            vs=[root[p[m],a,j] for m in ("utility","risk")]
            joint[f"{a}/{j}"]["F" if "F" in vs else "?" if "?" in vs else "P"]+=1
    assert counts==current["counts"] and joint==current["pairs"]
    possible={"P":[1],"F":[0],"?":[0,1]}
    for other,reported in current["selected_vs"].items():
        bounds=defaultdict(lambda:[0,0]); pairs_count=defaultdict(Counter)
        for src,track,arm,j in collapsed:
            if arm!="selected":continue
            v,c=root[src,arm,j],root[src,other,j]
            diffs=[x-y for x,y in product(possible[v],possible[c])]
            key=f"{track}/{j}"
            bounds[key][0]+=min(diffs);bounds[key][1]+=max(diffs)
            pairs_count[key]["unresolved" if "?" in (v,c) else "tie" if v==c else "win" if v=="P" else "loss"]+=1
        assert reported==dict(counts=pairs_count,bounds=bounds)
    assert sum(current["status"].values())==sum(current["stages"].values())==current["calls"]
    return len(expected),len(counts),len(joint)


if __name__=="__main__":
    print("Verified reference draw cells, track/arm/grader counts and pair totals:",check())
