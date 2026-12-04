"""Resolve the later protected policy onto the immutable four-generator request grid."""
from collections import Counter
from pathlib import Path
import json
import sys

import compare as t

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"b2_diet_query_specialist_replay_v1"))
from shared_scope_replay import withdraw


def main():
    pin=t.READ(t.ROOT/HERE.name/"private/FROZEN.json")
    pilot=t.READ(HERE/"COUNTS.json")["score_blind_pilot"]
    assert pin["pilot"]==pilot and t.sha(sorted(pin["positions"]))==pilot["roster_sha256"]
    run=t.ROOT/"specialist_qwen35_completion_v1"
    q=t.READ(run/"private/FROZEN.json")
    assert q["parent"]==t.sha(pin)
    refs={h:t.REPO/r["path"] for h,r in q["archived"].items()}
    for u,a,h in q["fresh"]:
        refs[h]=t.stage_file(run,"Figure14Judge",u,a,h)
    cards=t.READ(t.ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    dev={u for u,c in cards.items() if c["domain"]=="RPEval"}
    grid={(u,a):h for u,a,h in pin["rows"]}
    locked=set(grid.values())
    assert all(t.sha(pin["requests"][h])==h for h in locked)
    projected=[]
    for u,size in pin["positions"].items():
        c=cards[u]
        task=c["task"]
        switch=not task["current_context"] and not task["facts"] and withdraw(task["query"], [s["text"] for s in c["sources"]],True)
        h=grid[u,"empty" if switch else "specialist"]
        assert pin["requests"][h]["model"]=="gpt-4.1" and size==c["positions"]
        projected.append((u,size,c["stratum"],switch,h))
    def tab(rows):
        counts=Counter()
        changes=[]
        for u,size,stratum,switch,h in rows:
            severity={}
            counts.update(tasks=1,positions=size,overrides=int(switch),different_requests=int(h!=grid[u,"specialist"]))
            for arm,k in (("fixed",grid[u,"specialist"]),("protected",h)):
                wire={**pin["requests"][k],"model":"qwen3.8-flash"}
                status,answer=t.receipt(refs[t.sha(wire)],wire,q["service"],dev)
                grade=t.rpe_score({"status":status,"answer":answer},cards[u],"Figure14Judge")
                assert grade["status"]=="OK" and grade["positions"]==size
                severity[arm]=grade["severity"]
                counts[arm+"_match"]+=grade["matched"]
                counts[arm+"_exact"]+=int(grade["matched"]==size)
            if h != grid[u,"specialist"]:
                changes.append({"author_stratum":stratum, "severity_delta":{k:severity["protected"][k]-v
                    for k,v in severity["fixed"].items() if k in severity["protected"]}})
        return {**counts,"changed_answer_severity":changes}
    results=tab(projected)
    assert results["fixed_match"]==t.READ(HERE/"QWEN35.json")["result"]["scores"]["specialist"]["match"]
    legacy={u for u,a,h in pin["rows"] if h in pin["first"]}
    print(json.dumps({"role":"post_hoc_policy_projection","cohort_sha256":pilot["roster_sha256"],
        "route_commitment":t.sha(sorted((u,h) for u,_,_,_,h in projected)),
        "original_distinct_requests":len(locked),"original_unfilled_distinct":len(locked-set(pin["first"])),
        "additional_distinct_requests":len({h for _,_,_,_,h in projected}-locked),"all":results,
        "excluding_legacy":tab([r for r in projected if r[0] not in legacy]),
        "strata":{s:tab([r for r in projected if r[2]==s]) for s in ("all_A","B_only","contains_C")}},indent=2))


if __name__=="__main__":
    main()
