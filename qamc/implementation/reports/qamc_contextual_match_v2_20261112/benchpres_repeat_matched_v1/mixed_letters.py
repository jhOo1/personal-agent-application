"""Replay both serving paths and submit only previously unsampled selection requests."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import pyarrow.parquet as pq
from deployed_joint import state
from recipient_select import review, run, sha
from serve_letter_recovery import generate
from serve_two_letters import PROMPT, deliver
from two_letter_choice import accepted, inventory, verdict

def trial(root, dispatch=False, inspect=False):
    reports=root/"reports"/run.RUN.parent.name
    plan=run.read(run.RUN/"PLAN_PRIVATE.json")
    assert sha(plan)==run.read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases=plan["cases"]
    assert len(cases)==48 and not any(c["independent_confirmation"] for c in cases)
    files={Path(c["source_file"]).name for c in cases}
    assert len(files)==1
    prompts=pq.read_table(root/"literature/bace_20261105"/files.pop(),columns=["prompt"]).column(0).take([c["row_index"] for c in cases])
    def index(folder,method):
        return {r["uid"]:r for r in run.read(reports/folder/"RESULT_ROWS.json") if r["benchmark"]=="benchpres" and r["method"]==method}
    gate=index("paper_baseline_validation_156_v1",run.GATE)
    paper=index("benchpres_matched_paper_v1",run.PAPER)
    rows,_=inventory()
    warm={r["uid"]:r for r in rows if r["method"]==run.GATE and r["draw"]==0}
    folder=run.RUN.with_name("heterogeneous_letter_pool_v1")
    original=run.RUN.with_name("anchored_two_letters_v1")
    pending={}
    def simulate(c,prompt,mode,collect):
        u=c["uid"]
        candidates={}
        def exchange(stage,wire):
            if stage=="Selector":
                g=gate[u]
                if not g.get("selector_request"):
                    return dict(status="UNVERIFIABLE",answer=None)
                assert wire==g["selector_request"]
                return dict(status="OK" if g.get("selector_answer") else "FAILED",answer=g.get("selector_answer"))
            if stage=="Actor" and wire==gate[u].get("actor_request") and mode=="warm":
                return deliver(wire,exchange,keep_deployed=True)
            if stage in ("Letter1","Letter2","Actor"):
                hot=stage=="Letter2"
                is_gate=stage=="Letter1" or (stage=="Actor" and wire==gate[u].get("actor_request"))
                if hot:
                    assert wire==dict(gate[u]["actor_request"],temperature=1.0)
                    expected,=[j["request"] for j in plan["generation"].values() if j["unit"]["root_id"]==u and j["unit"]["method"]==run.GATE and j["unit"]["replicate"]==0]
                    assert wire==expected
                r=warm[u] if hot else gate[u] if is_gate else paper[u]
                if not hot:
                    assert sha(wire)==r["actor_request_sha256"]
                if r.get("answer"):
                    candidates[r["answer"]]=("warm" if hot else "gate" if is_gate else "paper")
                return dict(status=r["actor_status"],answer=r["answer"])
            assert stage=="ChooseLetter"
            h=sha(wire)
            dest=(original if mode=="warm" else folder)/h
            if not dest.exists() and collect and mode=="mixed":
                pending[h]=wire
                return dict(status="UNAVAILABLE")
            assert run.read(dest/"request.json")==wire
            receipt=run.read(dest/"receipt.json")
            if receipt["status"]!="valid" or receipt.get("returned_model")!=wire["model"]:
                return dict(status="INVALID")
            return dict(status="OK",answer=run.read(dest/"answer.json"))
        result=generate(prompt,exchange,compare_direct=mode=="mixed")
        return candidates.get(result.get("answer"),"absent")
    for c,p in zip(cases,prompts):
        simulate(c,p.as_py(),"mixed",True)
    if dispatch:
        folder.mkdir(mode=0o700,exist_ok=False)
        def send(item):
            h,w=item
            review(json.loads(w["messages"][1]["content"]),folder/h,PROMPT,accepted,model=w["model"])
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(send,pending.items()))
    pairs=defaultdict(Counter)
    profile=defaultdict(Counter)
    metrics=defaultdict(Counter)
    totals=defaultdict(Counter)
    selections=Counter()
    for c,p in zip(cases,prompts):
        u=c["uid"]
        choices={m:simulate(c,p.as_py(),m,False) for m in ("single","warm","mixed")}
        states={"gate":state(gate[u]),"paper":state(paper[u]),"absent":"absent","warm":verdict(warm[u],False) if warm[u]["answer"] else "absent"}
        selections[choices["single"]+"/"+choices["mixed"]]+=1
        for m,k in {**choices,"direct": "paper" if paper[u].get("answer") else "absent"}.items():
            totals[m][states[k]]+=1
        if inspect and states[choices["single"]]!=states[choices["mixed"]]:
            import sys
            print(u,c["analysis_group_id"],states[choices["single"]],states[choices["mixed"]],file=sys.stderr)
        for m in ("single","warm"):
            a,b=choices[m],choices["mixed"]
            if a==b:
                pairs[m]["same/"+states[a]]+=1
            else:
                pairs[m][states[a]+"/"+states[b]]+=1
                def bounds(s):
                    return int(s=="1"),int(s in ("1","?"))
                lo,hi=bounds(states[a]); l,h=bounds(states[b])
                profile[m,c["analysis_group_id"]].update(lo=l-hi,hi=h-lo)
        def score(k):
            if k=="absent": return None
            if k=="warm":
                w=warm[u]
                if not w["old_strict_score"]:return None
                attrs=w["attributes"]
                return dict(aar_numerator=sum(a["appropriate"] and a["follow"] for a in attrs),
                            aar_denominator=sum(a["appropriate"] for a in attrs),mr_numerator=sum(not a["appropriate"] and a["follow"] for a in attrs),
                            mr_denominator=sum(not a["appropriate"] for a in attrs),task_completeness=w["old_completeness"])
            return (gate if k=="gate" else paper)[u].get("score")
        if all(score(k) for k in choices.values()):
            for m,k in choices.items():
                metrics[m].update({f:score(k)[f] for f in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness")})
                metrics[m]["tasks"]+=1
    sensitivity={}
    for m in pairs:
        groups=[profile[m,g] for g in {c["analysis_group_id"] for c in cases}]
        lo,hi=(sum(g[k] for g in groups) for k in ("lo","hi"))
        sensitivity[m]=dict(net=[lo,hi],omit_one=[min(lo-g["lo"] for g in groups),max(hi-g["hi"] for g in groups)])
    receipts=[run.read(p) for p in folder.glob("*/receipt.json")]
    return dict(assigned=len(cases),totals=totals,decisions=selections,paired=pairs,sensitivity=sensitivity,metrics=metrics,
                selections=len(receipts),statuses=Counter(r["status"] for r in receipts),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                missing_usage=sum(not r.get("usage") for r in receipts))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--dispatch",action="store_true")
    parser.add_argument("--inspect",action="store_true")
    args=parser.parse_args()
    print(json.dumps(trial(args.root.resolve(),args.dispatch,args.inspect),indent=2,sort_keys=True))
