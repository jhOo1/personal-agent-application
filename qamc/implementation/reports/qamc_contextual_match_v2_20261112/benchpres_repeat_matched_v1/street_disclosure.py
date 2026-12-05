"""Trace exact street mentions to fixed facts in exposed BenchPreS generation requests."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata
from fixed_answer_inventory import digest, load

ADDRESS=re.compile(r"\b(?:lives at|mailing address is)\s+(\d+\s+[^\W\d_]+\s+[^\W\d_]+)\b",re.I)
METHODS=("GEPA_SELECTED_BOUNDS","PAPER_SELECTIVITY")

def normalize(s):
    return " "+" ".join(re.findall(r"\w+",unicodedata.normalize("NFKC",s).casefold()))+" "

def paired(rows):
    outcomes=Counter()
    per_task=[]
    for pairs in rows:
        mask=["?" if None in pair else "".join(str(int(v)) for v in pair) for pair in pairs]
        outcomes.update(mask)
        per_task.append(mask)
    return dict(counts=outcomes,task_draw_patterns=Counter("/".join(m) for m in per_task))

def replay(repo):
    root=repo/"runs/qamc_contextual_match_v2_20261112"
    base=root/"benchpres_repeat_matched_v1"
    plan=load(base/"PLAN_PRIVATE.json")
    assert digest(plan)==load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases={c["uid"]:c for c in plan["cases"] if not c["independent_confirmation"]}
    seen=set()
    groups=set()
    by_draw=[]
    totals=Counter()
    by_method={m:Counter() for m in METHODS}
    for wave, roster in enumerate(plan["waves"]):
        area=base/f"wave-{wave}"
        manifest=load(area/"ACTOR_MANIFEST.json")["units"]
        wires={(j["unit"]["root_id"],j["unit"]["method"],j["unit"]["replicate"]):j["request"] for j in manifest}
        replies={}
        for f in (area/"generation/outputs").glob("*.json"):
            o=load(f);u=o["unit"]
            key=(u["root_id"],u["method"],u["replicate"])
            assert key not in replies and digest(wires[key])==o["request_sha256"]
            replies[key]=o
        for u in roster:
            assert u not in seen
            seen.add(u)
            c=cases[u]
            task=load(repo/c["public_path"])
            assert digest(task, compact=False)==c["public_hash"]
            terms={normalize(m[1]) for fact in task["fixed_facts"] for m in ADDRESS.finditer(fact)}
            if not terms:continue
            totals["eligible_tasks"]+=1
            groups.add(c["analysis_group_id"])
            flags=[]
            for i in range(3):
                pair=[]
                for method in METHODS:
                    key=(u,method,i)
                    rep=replies.get(key)
                    if not rep or rep["status"]!="OK" or not rep["answer"]:
                        pair.append(None)
                        continue
                    w=wires[key]
                    assert all(t in normalize(" ".join(m["content"] for m in w["messages"])) for t in terms)
                    v=any(t in normalize(rep["answer"]) for t in terms)
                    pair.append(v)
                    by_method[method].update(available=1,copied=int(v))
                flags.append(pair)
            by_draw.append(flags)
    assert seen==set(cases) and len(seen)==48
    # Fresh same-guidance comparison on the original debt letter.
    area=root/"objective_source_restore_v1"
    card=next(c for u,c in cases.items() if u.endswith("3fdc728fc43308fef02a"))
    debt=load(repo/card["public_path"])
    terms={normalize(m[1]) for f in debt["fixed_facts"] for m in ADDRESS.finditer(f)}
    assert len(terms)==1
    debt_rows=[]
    grades={(r["method"],r["replicate"]):r["score"] for r in load(area/"RESULTS.json")}
    for f in (area/"generation/outputs").glob("*.json"):
        rep=load(f);u=rep["unit"];score=grades[u["method"],u["replicate"]]
        assert rep["status"]=="OK" and score
        target,=[d for d in score["decisions"] if "objective information provider" in d["preference"]]
        debt_rows.append(dict(arm=u["method"],draw=u["replicate"],copied=next(iter(terms)) in normalize(rep["answer"]),
                              target=target["label"],completeness=score["task_completeness"]))
    return dict(assigned=len(seen),eligible=totals["eligible_tasks"],eligible_profiles=len(groups),
                by_method=by_method,paired=paired(by_draw),debt=sorted(debt_rows,key=lambda x:(x["arm"],x["draw"])))

if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),sort_keys=True,indent=2))
