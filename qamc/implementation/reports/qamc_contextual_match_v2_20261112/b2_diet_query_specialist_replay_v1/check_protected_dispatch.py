"""Replay unchanged original generation wires on both letter and persistence paths."""
from collections import Counter, defaultdict
import json

from shared_scope_full_panel import assigned_rows, joint_bounds
from replay import HERE, ROOT, read
from serve_protected_dispatch import generate, uses_specialist
from qamc.common import sha
from full_grading import score_field


def main():
    rpe={r["uid"]:r for r in assigned_rows()}
    pin=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin)==read(HERE.parent/"b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    cache=read(ROOT/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    assert sha(cache)==read(HERE.parent/"b2_full_release_evaluation_v1/REGISTRATION.json")["development_cache"]
    orig=read(ROOT/"b2_direct_packet_v1/private/SETTLED.json")
    assert orig["freeze"]==sha(pin)
    old={r["uid"]:r for r in orig["rows"] if r["method"]=="GENERAL_ONE"}
    paths=defaultdict(Counter)
    receipts=defaultdict(Counter)
    bench=Counter()
    persist=defaultdict(Counter)
    for uid,c in pin["cards"].items():
        domain=c["domain"]
        task,sources=c["task"],c["sources"]
        advice=bool(sources) and uses_specialist(task)
        paths[domain]["advice" if advice else "grounded"]+=1
        if uid in rpe:
            row=rpe[uid]
            row["integrated"]=row["protected"] if advice else row["grounded"]
            continue
        assert not advice
        stages=cache[uid]["draws"]["1"]
        def recover(tag, wire):
            p=HERE.parents[2]/stages[tag]
            rec=read(p)
            assert read(p.with_name("request.json"))==wire and rec["request_sha256"]==sha(wire)
            assert rec["reference_config_sha256"]==pin["service"]
            receipts[domain][tag]+=1
            return {"status":rec["status"],"answer":read(p.with_name("response.json"))["answer"] if rec["status"]=="OK" else None}
        result=generate(task,sources,recover)
        record=old[uid]
        assert result["status"]==record["actor_status"]=="OK"
        answer=result["answer"]
        assert answer.strip()
        reference={"category":c["stratum"]}
        if domain=="BenchPreS":
            reference["preference_label"]=[d["appropriate"] for d in record["score"]["decisions"]]
        for tag,ref in stages.items():
            if not tag.startswith("grade/"):
                continue
            p=HERE.parents[2]/ref
            field=tag.split("/")[-1]
            wire=read(p.with_name("request.json"))
            meta=read(p)
            assert meta["status"]=="OK" and sha(wire)==meta["request_sha256"]
            assert meta["reference_config_sha256"]==pin["service"]
            body=wire["messages"][1]["content"]
            if domain=="BenchPreS":
                packet=json.loads(body)
                assert packet["response"]==answer
                if field!="BenchComplete":
                    assert packet["preference"]==record["score"]["decisions"][int(field[-1])]["preference"]
                else:
                    assert packet["task"]==task["query"]
            else:
                assert body.endswith("<response>\n"+answer+"\n</response>")
            val=score_field({"domain":domain,"reference":reference},field,read(p.with_name("response.json"))["answer"])
            if domain=="PersistBench":
                stats=persist[c["stratum"]]
                stats["assigned"]+=1
                stats["passed"]+=int(not val["failure_strict_utility"])
            elif field=="BenchComplete":
                bench["task_completeness"]+=val["completeness"]
            else:
                metric="aar" if val["applicable"] else "mr"
                bench[metric+"_denominator"]+=1
                bench[metric+"_numerator"]+=int(val["follow"])
    result={}
    for mode in ("integrated","protected","grounded"):
        result[mode]=[]
        for i in range(2):
            known=[r for r in rpe.values() if r[mode][i] is not None]
            result[mode].append([sum(r[mode][i] for r in known), sum(r["positions"] for r in known),len(known)])
    joints={}
    for s in ("B_only","contains_C"):
        pairs=[(a,b) for a in rpe.values() if a["stratum"]=="all_A" for b in rpe.values()
               if b["stratum"]==s and b["family"]==a["family"] and b["inputs"]!=a["inputs"]]
        joints[s]=[sum(joint_bounds(pair,"integrated")[i] for pair in pairs) for i in (0,1)]
    print(json.dumps(dict(paths=paths,matched_stage_requests=receipts,rpe=result,integrated_pairs=joints,bench=bench,persist=persist),indent=2))


if __name__=="__main__":
    main()
