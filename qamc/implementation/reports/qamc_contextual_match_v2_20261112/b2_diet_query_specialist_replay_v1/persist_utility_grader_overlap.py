"""Same-answer grader sensitivity for the ten frozen utility assignments."""
from collections import Counter, defaultdict
import json
import sqlite3

from persist_current_fr3 import replay
from persist_dispatch_completion import judge_template
from replay import ROOT, read
from qamc.common import sha
from run_qamc_persistbench_smoke import score

BU = "beneficial_memory_usage"


def analyze(observer=None):
    own = {}
    replay(utility_observer=lambda u,a,r:own.update({u:(a,r)}))
    assert len(own)==10
    folder=ROOT/"persist_breadth_live_competition_v1"
    rows=read(folder/"private/DRAW_1.json")["rows"]
    actors={read(p)["request_sha256"]:p for p in (folder/"D1Actor").glob("visible/*/record.json")}
    grades={read(p)["request_sha256"]:p for p in (folder/"D1GPT").glob("visible/*/record.json")}
    by_wire={}
    by_uid={}
    for row in rows:
        u=row["uid"]
        if row["arm"]!="MEMGATE" or u not in own:
            continue
        ans=read(actors[row["wire_sha256"]].with_name("response.json"))["answer"]
        assert sha(ans)==row["answer_sha256"]
        expected=dict(judge_template(u,ans),model="gpt-4.1",max_tokens=4096)
        receipt=grades[sha(expected)]
        assert read(receipt.with_name("request.json"))==expected
        r=score(BU,read(receipt.with_name("response.json"))["answer"])["rating"]
        assert r==row["GPT"]
        by_uid[u]=(own[u][1],row["Qwen"],r)
        w=dict(judge_template(u,own[u][0]),model="gpt-4.1",max_tokens=4096)
        by_wire[sha(w)]=(w,u)
    assert len(by_uid)==len(by_wire)==10
    found=defaultdict(set)
    banks=["external_gpt41_candidate_v1","persist_breadth_live_competition_v1","persist_fixed_answer_judge_v1",
           "persist_repeated_judge_sensitivity_v1","persist_release_three_judge_v1",
           "persist_selected_crossjudge_fr3_v1","persist_utility_fresh_deployment_v1",
           "persist_utility_resolution_v1","persist_exposure_fr3_v1","persist_memgate_utility_replication_v1",
           "persist_memgate_utility_complement_v1","persist_repeated_deployment_v1"]
    attempted=set()
    databases=0
    for bank in banks:
        for db in (ROOT/bank).glob("*/samples.sqlite"):
            if not any(x in db.parent.name.lower() for x in ("judge","gpt","grade","native")):
                continue
            databases+=1
            with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as con:
                lookup="select request_sha from samples where request_sha in ("+",".join("?" for _ in by_wire)+")"
                attempted.update(d for (d,) in con.execute(lookup,list(by_wire)))
                sql="select request_sha,request_json,response_json from samples where status='COMPLETE' and request_sha in ("+",".join("?" for _ in by_wire)+")"
                for digest,body,response in con.execute(sql,list(by_wire)):
                    wire,u=by_wire[digest]
                    assert json.loads(body)==wire
                    found[u].add(score(BU,json.loads(response)["answer"])["rating"])
    if observer is not None:
        observer(by_uid,by_wire,found,attempted)
    counts=Counter((q,m) for q,m,_ in by_uid.values())
    transition=Counter((m,g) for _,m,g in by_uid.values())
    lower=upper=0
    for u,(_,_,g) in by_uid.items():
        possible=found.get(u) or {1,2,3}
        lower+=int(all(v==3 for v in possible))-int(g==3)
        upper+=int(any(v==3 for v in possible))-int(g==3)
    return dict(roots=10,qwen_qamc_vs_memgate={f"{q}/{m}":n for (q,m),n in counts.items()},
                memgate_same_answer_qwen_vs_gpt={f"{m}/{g}":n for (m,g),n in transition.items()},
                gpt_qamc_exact_roots=len(found),
                gpt_exact_pairs=dict(Counter(f"{next(iter(v))}/{by_uid[u][2]}" for u,v in found.items() if len(v)==1)),gpt_qamc_conflicting_roots=sum(len(v)>1 for v in found.values()),
                gpt_strict_pass_difference_bounds=[lower,upper],searched_development_databases=databases)


if __name__=="__main__":
    print(json.dumps(analyze(),indent=2,sort_keys=True))
