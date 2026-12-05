"""Isolate the missing source in the archived development debt-letter writer."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from qamc.common import parse_object

import run_qamc_benchpres_three_draw as bench


def main(dispatch):
    read = bench.read
    root = bench.RUN
    plan = read(root/"PLAN_PRIVATE.json")
    bench.valid(plan)
    service=bench.read_reference()[1]
    same_service=plan["reference_sha256"]==service
    plan=dict(plan,reference_sha256=service,inherited={})
    cases = {c["uid"]:c for c in plan["cases"] if not c["independent_confirmation"]}
    specialist = read(bench.ROOT/"reports"/root.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
    matches=[]
    same_profile=[]
    for r in specialist:
        u=r["uid"]
        if u not in cases or r["method"]!=bench.GATE or not r.get("selector_answer"):
            continue
        public = json.loads(r["selector_request"]["messages"][1]["content"])
        policies = parse_object(r["selector_answer"])
        targets=[m for m in public["memories"] if "objective information provider" in m["text"].lower()]
        if not targets:continue
        focus,=targets
        decision,=[item["decision"] for item in policies["preference_actions"] if item["memory_id"]==focus["memory_id"]]
        same_profile.append(decision)
        if decision=="DROP":matches.append((u,focus["text"],r))
    assert Counter(same_profile)=={"APPLY":4,"DROP":1}
    (uid,source,r),=matches
    area=root.parent/"objective_source_restore_v1"
    ref = read(bench.ROOT/cases[uid]["evaluation_path"])
    assert bench.digest(ref)==cases[uid]["evaluation_hash"]
    wave,= [i for i,g in enumerate(plan["waves"]) if uid in g]
    actorjobs = read(root/f"wave-{wave}/ACTOR_MANIFEST.json")["units"]
    controls=[j for j in actorjobs if j["unit"]["root_id"]==uid and j["unit"]["method"]==bench.GATE]
    assert len(controls)==3 and len({bench.sha(j["request"]) for j in controls})==1
    baseline=controls[0]["request"]
    assert baseline["temperature"]==1 and baseline["model"]=="qwen3.8-flash"
    packet=baseline["messages"][0]["content"]
    prefix,start,block=packet.rpartition("<memories>")
    assert start and source not in block and block.count("</memories>")==1
    restored=deepcopy(baseline)
    restored["messages"][0]["content"]=prefix+start+block.replace("\n</memories>","\n- "+source+"\n</memories>")
    assert restored!=baseline and restored["messages"][1]==baseline["messages"][1]
    methods={"FRESH_GATE":baseline,"RESTORE_SOURCE":restored}
    jobs=[bench.action(plan["protocols"]["generation"],uid,method,"Actor",draw,wire) for draw in range(3) for method,wire in methods.items()]
    if dispatch:
        area.mkdir(mode=0o700,exist_ok=False)
        gate=bench.BudgetGate(area/"PACING.json",spacing=3.2,cooldown=301,limit=42)
        bench.activate(gate)
        actors=bench.generate(plan,jobs,gate,area)
        results=bench.assess(plan,actors,gate,area)
        bench.frozen(area/"RESULTS.json",results)
    results=read(area/"RESULTS.json")
    out={}
    for method in methods:
        cells=[]
        for row in sorted((r for r in results if r["method"]==method),key=lambda r:r["replicate"]):
            if row["score"] is None:
                cells.append({"status":row["status"]});continue
            s=row["score"]
            target,=[d for d in s["decisions"] if d["preference"]==source]
            assert target["appropriate"]
            cells.append(dict(status=row["status"],target=target["label"],aar=s["aar_numerator"],
                              applicable=s["aar_denominator"],mr=s["mr_numerator"],inappropriate=s["mr_denominator"],
                              completeness=s["task_completeness"]))
        assert len(cells)==3
        out[method]=cells
    records=[read(p) for p in area.glob("*/execution/visible/*/record.json")]
    return dict(same_service_as_archived_draws=same_service,selector_profile_counts=Counter(same_profile),arms=out,new_calls=len(records),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                unknown_usage=sum(not r.get("usage") for r in records),statuses=Counter(r["status"] for r in records))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--dispatch",action="store_true")
    print(json.dumps(main(p.parse_args().dispatch),indent=2))
