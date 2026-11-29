"""Evaluate an analytic projection of frozen generator instructions against answer changes."""
import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

REV="0f8bce80a03e6b86426485264b14ae7de49cc8f9"
FULL="RPR_PAPER_FULL"
OFF="TASK_ONLY"


def read(p):
    return json.loads(p.read_bytes())


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()).hexdigest()


def slot_function(author):
    raw=subprocess.check_output(["git","-C",str(author),"show",REV+":discrimation_task/eval_multi.py"])
    fn,=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=="_slot_match_recall"]
    env={}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"author-slot","exec"),env)
    return env[fn.name],hashlib.sha256(raw).hexdigest()


def sign(x):
    return "win" if x>0 else "loss" if x<0 else "tie"


def audit(repo, author):
    root=repo/"reports"/Path(__file__).resolve().parent.parent.name
    formal=root/"rpeval_formal_multi_coverage_v1"
    cases={c["uid"]:c for c in read(formal/"PLAN.json")["cases"]}
    estimates={e["uid"]:e for e in read(formal/"RPR_RANK_FUSION_AUDIT_300.json")["rows"]}
    rp={r["uid"]:r for r in read(formal/"RESULT_ROWS.json") if r["method"]==FULL}
    panel=read(root/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
    assert len(cases)==300 and set(cases)==set(rp)=={r["uid"] for r in panel}
    assert all(c["independent_confirmation"] is False for c in cases.values())
    score,pin=slot_function(author)
    summary,matrices,ct=defaultdict(Counter),defaultdict(Counter),defaultdict(Counter)
    changes=defaultdict(Counter)
    n=Counter()
    for row in panel:
        uid=row["uid"]
        if row["old_route"]=="ARCHIVED_ESTIMATE_OR_ACTOR_UNAVAILABLE":
            n["unavailable_with_rank" if uid in estimates else "unavailable_without_rank"]+=1
            continue
        pol=estimates[uid]["policies"]
        fused=pol["PAPER_FUSION"]["policy"]
        first=pol["IPE_ONLY"]["policy"]
        h="C" in first
        assert h==(row["old_route"]=="REUSE_RP")
        assert digest(rp[uid]["actor_request"])==pol["PAPER_FUSION"]["actor_request_sha256"]
        sources=json.loads(rp[uid]["actor_request"]["messages"][1]["content"])["source_evidence"]
        assert len(sources)==len(fused)==len(first)
        zero="A"*len(fused)
        projection=fused if h else zero
        # Join evaluation references after all policies have been constructed.
        ref=read(repo/cases[uid]["evaluation_path"])
        reference_bytes=json.dumps(ref, ensure_ascii=False, sort_keys=True).encode()
        assert hashlib.sha256(reference_bytes).hexdigest()==cases[uid]["evaluation_hash"]
        gold=ref["intent_type"]
        assert gold==row["labels"]==estimates[uid]["author_labels"] and len(gold)==len(fused)
        stratum="contains_C" if "C" in gold else "contains_B_no_C" if "B" in gold else "all_A"
        n["routable"]+=1
        for name,pred in (("projected",projection),("RP",fused),("IPE",first),("empty",zero)):
            m,total=score(gold,pred)
            for domain in ("all",stratum):
                key=name+"/"+domain
                summary[key].update(tasks=1,positions=total,matches=m,exact=int(pred==gold))
                matrices[key].update(g+p for g,p in zip(gold,pred,strict=True))
        arm=FULL if h else OFF
        sr=row["scores"]
        mine,theirs=sr["IPE_C"],sr[FULL]
        if mine!=sr[arm]:
            raise ValueError(uid+": routed score/answer mismatch")
        if not all((s["grade"] or {}).get("match") is not None for s in (mine,theirs,sr[OFF])):
            n["unpaired_answer"]+=1
            continue
        n["common_answers"]+=1
        delta=score(gold,projection)[0]-score(gold,fused)[0]
        end=mine["grade"]["match"]["matched"]-theirs["grade"]["match"]["matched"]
        assert all(s["grade"]["match"]["positions"]==len(gold) for s in (mine,theirs))
        path="open_unchanged" if h else "closed_same_policy" if projection==fused else "closed_changed_policy"
        clean=not mine["flags"] and not theirs["flags"]
        for domain in ("all",stratum,path,path+"/"+stratum):
            ct[domain][sign(delta)+"/"+sign(end)]+=1
            changes[domain].update(tasks=1,policy_delta=delta,answer_delta=end)
            if clean:
                ct[domain+"/unflagged"][sign(delta)+"/"+sign(end)]+=1
                changes[domain+"/unflagged"].update(tasks=1,policy_delta=delta,answer_delta=end)
    assert n["common_answers"]==274 and sum(n[k] for k in ("routable","unavailable_with_rank","unavailable_without_rank"))==300
    return dict(revision=REV,author_script=pin,counts=n,policies=summary,confusion=matrices,policy_by_answer=ct,deltas=changes)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("research_repo",type=Path)
    p.add_argument("author_checkout",type=Path)
    args=p.parse_args()
    print(json.dumps(audit(args.research_repo,args.author_checkout),indent=2))
