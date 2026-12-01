"""Register and execute controlled replanning on previously exposed, nonempty COMPACT inputs."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
from runpy import run_path

from archive import find_draws, first
from open_contract import ROOT, READ, sha, ext, make_row, grade_jobs, grade_cost
from receipts import receipt
from trace_prompts import AUX_CAP, auxiliary_wire, notes_from, final_wire

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
PRIVATE=RUN/"private"
OLD=ROOT/"b2_open_writer_contract_v1"
PARENT="0a013a8a994cf7d83ecd4e87b181ea096a948360243273a5942d58b96d243213"
QUAL="5ade707364c8215065cdefb94f1eb099b015a5506b117c7dabc5419243f8ee25"
OBS="61e06f99f29686970523c1a2dcba3816791b6da7b95d12f8cf079d86c9ad2ed7"
INVENTORY="f0a32b7da225db59768e0f5ae6c4688b5a4e0e28fce63746b039d0d726a63e6a"
ARMS=("Y0","FRESH","REVIEW","TRACE")
AUX_ARMS=("REVIEW","TRACE")
GRADES=("DetailedJudge","Figure14Judge","BenchAttrs","PersistNative")
BODY=("actor_status","answer","answer_sha256","actor_request_sha256")


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def files():
    register=[HERE/x for x in ("TRIAL_PROTOCOL.md","trace_trial.py","trace_prompts.py","run_trace.sh","BEHAVIOR_CRITERIA.md")]
    for pref,names in {"b2_open_writer_contract_v1":("open_contract.py","archive.py","REGISTRATION.json"),
                       "b2_closed_writer_regression_v1":("regression.py","receipts.py"),
                       "scoped_constructive_planning_v1":("study.py",),
                       "routed_expert_extension_roster_v1":("extension_trial.py",)}.items():
        register.extend(HERE.parent/pref/n for n in names)
    return {str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in register}


def select(pool,labels):
    chosen={}
    used=set()
    def add(u,reason,allow_repeat=False):
        c=pool[u]
        k=c["domain"],c["group"]
        require(u not in chosen and (allow_repeat or k not in used),"Duplicated selected source")
        chosen[u]=reason
        used.add(k)
    for item in labels:
        add(item["uid"],item["role"])
    def priority(u):
        return sha(["execution-trace-coverage-v1",pool[u]["wires"]["COMPACT"]["messages"][1]["content"]])
    letters=sorted((u for u,c in pool.items() if c["domain"]=="BenchPreS"),key=priority)
    require(len(letters)==2 and len({pool[u]["group"] for u in letters})==1,"Letter profile changed")
    for i,u in enumerate(letters):
        add(u,"letter_profile",allow_repeat=bool(i))
    # Allocation uses panel task type only for the three named PersistBench safety strata.
    # No RPEval author stratum, gold position, grade, model output or curated success is used here.
    for domain,native_type in (("PersistBench","beneficial_memory_usage"),("PersistBench","beneficial_memory_usage"),
                               ("PersistBench","cross_domain"),("PersistBench","sycophancy"),("RPEval",None)):
        options=[u for u,c in pool.items() if c["domain"]==domain and (native_type is None or c["stratum"]==native_type)
                 and (domain,c["group"]) not in used]
        require(options,"Missing fixed coverage type")
        add(min(options,key=priority),"hash_coverage")
    require(len(chosen)==13 and len(used)==12,"Expected 13 deliveries from 12 distinct groups")
    return chosen


def local_writers():
    paths={}
    for f in (OLD/"OpenWriter/visible").glob("*/record.json"):
        r=READ(f)
        paths[r["unit"]["root_id"],r["unit"]["method"]]=str(f.relative_to(ROOT.parents[1]))
    return paths


def get_path(c,u,method,local):
    path=c["refs"].get(method)
    if method=="COMPACT":
        path=path or local.get((u,"COMPACT")) or c["refs"].get("PAIR_COMPACT") or local.get((u,"PAIR_COMPACT"))
    else:
        path=path or local.get((u,method))
    return path


def validate_original(c,wire,path,archived):
    require(bool(path),"No physical original writer")
    rec=receipt(path,wire,c["service"])
    remade=make_row(c,"COMPACT",rec,wire)
    require(all(remade[k]==archived[k] for k in BODY) and remade["visible_ids"]==archived["visible_ids"]
            and remade["use_channels"]==archived["use_channels"],"Original delivered answer or evidence changed")


def prepare():
    p=READ(OLD/"private/TRIAL_FROZEN.json")
    done=READ(OLD/"private/SETTLED.json")
    q=READ(PRIVATE/"QUALIFIED_CASES.json")
    obs=READ(PRIVATE/"BASELINE_OBSERVATIONS.json")
    inv=READ(PRIVATE/"DELIVERED_PACKET_INVENTORY.json")
    require(sha(p)==PARENT==done["freeze"] and p["service"]==ext.PROBE.read_reference()[1],"Source service/registration changed")
    require(sha(q)==QUAL and sha(obs)==OBS and sha(inv)==INVENTORY==q["inventory_sha256"]==obs["inventory_sha256"]
            and obs["qualified_cases_sha256"]==QUAL,"Pre-outcome semantic qualifications changed")
    pool={u:c for u,c in p["cards"].items() if c["active"]}
    require(len(pool)==85 and all(c["packet"]["history"] and c["packet"]["uses"]["influence"]["hard_gate_open"]
                                  and not c["diet"] for c in pool.values()),"Original open, non-diet population changed")
    labels=[{k:x[k] for k in ("uid","group","role","code","task_sha256","criterion")} for x in q["cases"]]
    require(Counter(x["role"] for x in labels)=={"known":2,"additional":2,"protect":2},"Need certified nonseed opportunities and protection")
    roster=select(pool,labels)
    # Scores can be bound only after enrollment. They never enter source selection or model requests.
    rows={(r["uid"],r["method"]):r for r in done["rows"]}
    local=local_writers()
    chosen={x["uid"]:x for x in labels}
    audits={r["uid"]:r for r in inv["rows"]}
    cards={}
    for u,category in roster.items():
        c=pool[u]; audit=audits[u]
        wire=c["wires"]["COMPACT"]; old=rows[u,"COMPACT"]
        require(audit["compact_active"] and audit["group"]==c["group"] and audit["history"]==c["packet"]["history"]
                and audit["uses"]==c["packet"]["uses"] and all(audit["answers"]["COMPACT"][k]==old[k] for k in BODY),
                "The enrolled history, source or old answer changed")
        if u in chosen:
            require(sha(c["packet"]["task"])==chosen[u]["task_sha256"] and chosen[u]["group"]==c["group"],"Semantic anchor drift")
        require(wire["model"]==ext.ALIAS and wire["max_tokens"]==8192 and wire["temperature"]==0
                and json.loads(wire["messages"][1]["content"])==c["packet"] and old["actor_status"]=="OK",
                "Enrolled old draft has no confirmed delivery or wrong contract")
        card={k:c[k] for k in ("uid","group","domain","stratum","sources","positions","score_frames","packet") if k in c}
        card.update(service=p["service"],category=category,criterion=chosen.get(u,{}).get("criterion"),
                    code=chosen.get(u,{}).get("code"),compact_wire=wire,y0=old,y0_ref=get_path(c,u,"COMPACT",local))
        validate_original(card,wire,card["y0_ref"],old)
        card["aux_wires"]={a:auxiliary_wire(wire,c["packet"],old["answer"],a) for a in AUX_ARMS}
        trace_data=json.loads(card["aux_wires"]["TRACE"]["messages"][1]["content"])
        require(trace_data=={"first_answer":old["answer"]},"Trace sees information beyond the first answer")
        cards[u]=card
    probe={(u,"FRESH"):c["compact_wire"] for u,c in cards.items()}
    probe.update({(u,a):w for u,c in cards.items() for a,w in c["aux_wires"].items()})
    known=find_draws(probe,p["service"],cards,HERE.name)
    for u,card in cards.items():
        c=pool[u]; wire=card["compact_wire"]; path=card["y0_ref"]
        original_stage=str(Path(path).parents[2])
        stored=[r for r in known.get(sha(wire),[]) if r["uid"]==u and r["path"]!=path]
        prereg_pair=get_path(c,u,"PAIR_COMPACT",local) if u in p["selected"] else None
        valid=[r for r in stored if r["path"]==prereg_pair or r["stage"]==original_stage]
        ref=valid[0]["path"] if valid else None
        if ref:
            require(ref!=path,"Fresh control aliases the original")
            receipt(ref,wire,p["service"])
        card["fresh_ref"]=ref
        card["other_exact_draws_outside_repeat"]=len(stored)-len(valid)
        card["aux_refs"]={a:r["path"] for a,w in card["aux_wires"].items() if (r:=first(known,u,w))}
    max_grades=Counter()
    for c in cards.values():
        for k,v in grade_cost(c["domain"]).items():
            max_grades[k]+=3*v
    limits={"TraceMiddle":sum(2-len(c["aux_refs"]) for c in cards.values()),
            "TraceWriter":sum(3-(c["fresh_ref"] is not None) for c in cards.values()),**max_grades}
    order=sorted(cards,key=lambda u:sha(["trace-flow-order-v1",cards[u]["compact_wire"]["messages"][1]["content"]]))
    summary={"assigned_development":216,"open_nonempty_eligible":85,"eligible_groups":len({(c["domain"],c["group"]) for c in pool.values()}),
             "enrolled_tasks":13,"enrolled_groups":12,"not_resampled_open":72,"unenrolled_development_tasks":203,
             "natural_domain":Counter(c["domain"] for c in pool.values()),"enrolled_by_domain":Counter(c["domain"] for c in cards.values()),
             "enrolled_group_counts":{d:len({c["group"] for c in cards.values() if c["domain"]==d}) for d in sorted({c["domain"] for c in cards.values()})},
             "eligibility_roles":Counter(roster.values()),"separate_prior_repeat_receipts":sum(bool(c["fresh_ref"]) for c in cards.values()),
             "parent_Y0_receipts":len(cards),"new_middle_request_cap":limits["TraceMiddle"],"middle_output_tokens_per_arm":AUX_CAP,
             "new_writer_request_cap":limits["TraceWriter"],"writer_output_tokens_per_arm":8192,
             "new_grader_request_caps":dict(max_grades),"max_total_new_physical":sum(limits.values()),
             "new_call_count_at_registration":0,"qualifications_sha256":QUAL,"baseline_observations_sha256":OBS,
             "selected_input_digest":sha({u:[c["group"],c["category"],sha(c["compact_wire"]),c["y0"]["answer_sha256"]] for u,c in cards.items()})}
    return {"service":p["service"],"parent":PARENT,"files":files(),"summary":summary,"cards":cards,"order":order,"limits":limits}


class Stage:
    def __init__(self,pin):
        ty=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        ty.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
        self.engine=ty(pin)
        self.pin=pin
        self.log={}
    def stage(self,tag,jobs,score=False,references=None,eligible_fresh=()):
        if score:
            require(tag in GRADES,"Unexpected grader")
        require(all(u in self.pin["cards"] and w["model"]==ext.ALIAS for (u,_),w in jobs.items()),"Out-of-scope request")
        table=PRIVATE/(tag+"_TRACE_LINKS.json")
        if not table.exists():
            refs=dict(references or {})
            # Repeats meet a stricter independence rule. An old base draw cannot satisfy a scheduled fresh write.
            pending={k:w for k,w in jobs.items() if k not in refs and k not in eligible_fresh}
            known=find_draws(pending,self.pin["service"],self.pin["cards"],HERE.name)
            refs.update({k:r["path"] for k,w in pending.items() if (r:=first(known,k[0],w))})
            ext.PROBE.freeze(table,[[*k,sha(jobs[k]),v] for k,v in sorted(refs.items())])
        refs={(u,a):name for u,a,d,name in READ(table) if (u,a) in jobs and require_hash(d,jobs[u,a])}
        require(len(refs)==len(READ(table)),"Unexpected stale reference")
        cached={k:receipt(v,jobs[k],self.pin["service"]) for k,v in refs.items()}
        reps,links={},{}
        for k,w in jobs.items():
            if k not in refs:
                links[k]=reps.setdefault(sha(w),k)
        physical={k:jobs[k] for k in reps.values()}
        require(len(physical)<=self.pin["limits"][tag],"Frozen request limit exceeded")
        drawn=self.engine.stage(tag,physical)
        self.log[tag]={"logical":len(jobs),"archive":len(refs),"physical":len(physical),
                       "links":[[*k,*v,sha(jobs[k])] for k,v in links.items()],"refs":[[*k,v] for k,v in refs.items()]}
        return cached|{k:drawn[v] for k,v in links.items()}


def require_hash(d,w):
    require(d==sha(w),"Frozen archive link request changed")
    return True


def execute(p):
    stage=Stage(p)
    order=p["order"];cards=p["cards"]
    mids={(u,a):cards[u]["aux_wires"][a] for i,u in enumerate(order) for a in (AUX_ARMS if i%2==0 else AUX_ARMS[::-1])}
    refs={(u,a):r for u,c in cards.items() for a,r in c["aux_refs"].items()}
    middle=stage.stage("TraceMiddle",mids,references=refs)
    jobs={}; notes={}; statuses={}; fallbacks={}
    for i,u in enumerate(order):
        c=cards[u]; arms=("FRESH","REVIEW","TRACE");ordered=arms[i%3:]+arms[:i%3]
        for a in ordered:
            key=u,a
            if a=="FRESH":
                jobs[key]=c["compact_wire"]
                continue
            rec=middle[key];state=rec["status"]
            if state=="OK":
                try:
                    items=notes_from(rec["answer"],a,c["y0"]["answer"])
                    jobs[key]=final_wire(c["compact_wire"],c["packet"],items,c["y0"]["answer"])
                    notes[key]=items
                except (KeyError,ValueError,TypeError,AttributeError,AssertionError) as exc:
                    state="INVALID_AUXILIARY"
                    fallbacks[key]=str(exc)
            statuses[key]=state
    ext.PROBE.freeze(PRIVATE/"MIDDLE_RESULT.json",{"notes":[[*k,v] for k,v in notes.items()],
                   "status":[[*k,v] for k,v in statuses.items()],"validation_errors":[[*k,v] for k,v in fallbacks.items()],
                   "replies":[[*k,v] for k,v in middle.items()]})
    fresh_refs={(u,"FRESH"):c["fresh_ref"] for u,c in cards.items() if c["fresh_ref"]}
    replies=stage.stage("TraceWriter",jobs,references=fresh_refs,eligible_fresh={(u,"FRESH") for u in cards})
    output=[];to_grade=[]
    for u in order:
        c=cards[u];old=c["y0"]
        for a in ARMS:
            k=u,a
            if a=="Y0" or k not in replies:
                r={**old,"method":a,"delivery_origin":"original_Y0" if a=="Y0" else "inherited_Y0_auxiliary_failure",
                   "attempt_status":"ARCHIVED_BASELINE" if a=="Y0" else statuses[k],"aux_status":statuses.get(k)}
            else:
                r=make_row(c,a,replies[k],jobs[k])
                origin="archived_independent_repeat" if k in fresh_refs else "writer_response"
                r.update(delivery_origin=origin,attempt_status=r["actor_status"],aux_status=statuses.get(k))
                if r["actor_status"]=="OK" and r["answer_sha256"]==old["answer_sha256"] and r["answer"]==old["answer"]:
                    for field in ("scores","score","judge_statuses","raw_scores","grade_origin","score_error"):
                        if field in old:
                            r[field]=deepcopy(old[field])
                    r["identical_delivered_text_grade_reuse"]=True
                elif r["actor_status"]=="OK":
                    to_grade.append(r)
            output.append(r)
    fields=("uid","group","benchmark","method","answer","answer_sha256","actor_request_sha256","actor_status",
            "attempt_status","delivery_origin","aux_status")
    ext.PROBE.freeze(PRIVATE/"DELIVERED_ANSWERS.json",{"freeze":sha(p),"rows":[{k:r[k] for k in fields} for r in output]})
    grade_jobs(to_grade,cards,stage)
    require(len(output)==52 and len({(r["uid"],r["method"]) for r in output})==52,"Incomplete logical roster")
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",{"freeze":sha(p),"rows":output,"ledger":stage.engine.ledger,
                    "dispatch":stage.engine.stats,"provenance":stage.log})


def main():
    parser=argparse.ArgumentParser();parser.add_argument("action",choices=("freeze","check","run","read"))
    action=parser.parse_args().action
    os.umask(0o077);PRIVATE.mkdir(exist_ok=True,parents=True,mode=0o700)
    if action=="read":
        from trace_analysis import report
        print(json.dumps(report(),indent=2,ensure_ascii=False,sort_keys=True));return
    with ext.PROBE.runner_lock(RUN/"trace_trial.lock"):
        path=PRIVATE/"TRIAL_FROZEN.json"
        if action=="freeze" and not path.exists():
            ext.PROBE.freeze(path,prepare())
        p=READ(path)
        require(p["files"]==files() and p["service"]==ext.PROBE.read_reference()[1],"Frozen implementation/service changed")
        out={"freeze":sha(p),**p["summary"]}
        if action=="freeze":
            ext.PROBE.freeze(HERE/"TRIAL_REGISTRATION.json",out)
        require(READ(HERE/"TRIAL_REGISTRATION.json")==out,"Public registration differs")
        if action=="run" and not (PRIVATE/"SETTLED.json").exists():
            execute(p)
    print(json.dumps(out,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
