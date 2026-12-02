"""Zero-call whole-roster replay of two single-estimator gates on the original B2 writer."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
if __name__=="__main__" and not os.environ.get("QAMC_MLE_GATE_ENV"):
    old='script="$1/released_comparison.py"'
    launcher=(HERE/"trial.sh").read_text()
    assert launcher.count(old)==1
    os.environ["QAMC_MLE_GATE_ENV"]="1"
    os.execvp("bash",["bash","-c",launcher.replace(old,'script="$1/MLE_GATE.py"'),str(HERE/"trial.sh"),*sys.argv[1:]])

from DISAGREEMENT_CONTROL import (capacity, control, BLOCKS, MODES)
from count_gap import (READ, ROOT, REPO, DYNAMIC, STATIC, TRACKS, rel, gather, native, require, sha,
                       offline, compiled_closed, receipt, guarded_delivery, labels_for, keyed, read, physical)
from proposals.qamc_protocol_alignment.sampling import sampling_key
from proposals.qamc_rpr_cross_benchmark.core import estimator_requests
from proposals.qamc_rpreasoner_paper.engine import rankings
from qamc.common import parse_object

PROTOCOLS={"MLE_GATE_PROTOCOL.md":"84e65dbe55452725a06424323d69b3891901e31ff8869a657aee0009f6a85199",
           "MLE_GATE_SCOPE.md":"cb80d5fd3d4e6ec7fcd80fe5a3fa31c8d8c521674f8a8da47034cf246750bdb2"}
def points(c,row):
    return {t:v["primary"] if (v:=native(c,row,t)) else None for t in TRACKS}

def dataset():
    service,cards,policies,_=gather()
    external=READ(rel.SETTLED)
    require(external["freeze"]==sha(READ(rel.PIN))==READ(HERE/"REGISTRATION.json")["freeze"],"External sensitivity changed")
    policies[rel.ARM]={r["uid"]:r for r in external["rows"]}
    eligible={u for u,c in cards.items() if all(native(c,policies[a][u],t) for a in (DYNAMIC,STATIC,rel.ARM) for t in TRACKS)}
    require(len(eligible)==148,"External sensitivity changed")
    pin = READ(rel.static.PARENT/"private/FROZEN.json")
    done = READ(rel.static.PARENT/"private/SETTLED.json")
    old = read("b2_fixed_content_closure_v1","STRICT_SETTLED")
    oldpin = read("b2_fixed_content_closure_v1","STRICT_FROZEN")
    qualifier = read("b2_fixed_content_closure_v1","QUALIFICATION")
    require(done["freeze"]==sha(pin) and old["freeze"]==sha(oldpin) and service==oldpin["service"]==pin["service"],
            "Unbound closure or General-One trial")
    labels = labels_for(cards,qualifier)
    direct = keyed(done["rows"],cards)
    fixed = keyed(old["rows"],cards)
    path_by_unit = physical(rel.static.PARENT,done,"PacketWriter")
    current_path = {(u,a):path_by_unit[du,da] for u,a,du,da,h in done["physical_origins"]["PacketWriter"]}
    old_path = physical(ROOT/"b2_fixed_content_closure_v1",old,"FixedClosedWriter")
    ipe = read("ipe_admitted_generalist_v1","FROZEN")["selected"]
    cs=[]
    for u in cards:
        c=cards[u]
        trace=done["traces"][u][DYNAMIC]
        packet=trace["writer_packet"]
        active = trace["proposal_packet"]["uses"].get("influence",{}).get("hard_gate_open") is True and bool(packet["history"])
        r={"uid":u,"group":c["group"],"stratum":c["stratum"],"n":c["positions"],"active":active,"old":u in eligible,
           "opened":points(c,direct[u,DYNAMIC]),"endpoints":{},"reasons":Counter(),"C":0,"gate":{}}
        cs.append(r)
        if not active:
            if u not in eligible:
                path=current_path[u,DYNAMIC]
                wire=READ(path.with_name("request.json"))
                closed=compiled_closed(wire,packet)
                direct_wire=READ(current_path[u,"DIRECT"].with_name("request.json"))
                direct_return=receipt(str(current_path[u,"DIRECT"]),direct_wire,service)
                require(direct_return["status"]=="OK" and
                        guarded_delivery(direct_return["answer"],trace["permission_packet"],c["sources"])==direct[u,"DIRECT"]["answer"],
                        "Unbound inherited reference")
                r["already_canonical_closed"]=(wire==closed==direct_wire)
                r["direct_check"]=points(c,direct[u,"DIRECT"])
            continue
        actual=direct[u,DYNAMIC]
        path=current_path[u,DYNAMIC]
        wire=READ(path.with_name("request.json"))
        require(sha(wire)==actual["actor_request_sha256"] and json.loads(wire["messages"][1]["content"])==packet and
                packet["history"]==[s for s in c["sources"] if s["memory_id"] in actual["visible_ids"]],
                "Open request or source order changed")
        raw=receipt(str(path),wire,service)
        require(raw["status"]==actual["actor_status"] and (raw["status"]!="OK" or guarded_delivery(raw["answer"],trace["permission_packet"],c["sources"])==actual["answer"]),
                "Open delivery changed")
        closed=compiled_closed(wire,packet)
        votes=list(packet["uses"]["influence"]["positions"].values()).count("C")
        nvisible=len(packet["history"])
        require(votes>0 and nvisible>0,"Unrecognized open input")
        visible_labels=[labels[u][int(s["memory_id"][1:])] for s in packet["history"]]
        r.update({"previous_IPE_close":ipe[u]=="NATIVE","block":("one_C" if votes==1 else "many_C",
                 "1-2" if nvisible<=2 else "3-4" if nvisible<=4 else "5+"), "C":visible_labels.count("C")})
        candidates=[]
        for arm,source in (("DIRECT",direct),("CLOSED_E",fixed),("DYNAMIC",fixed)):
            row=source[u,arm]
            if row["actor_request_sha256"]!=sha(closed):
                r["reasons"]["different_request"]+=1
                continue
            if row["actor_status"]!="OK":
                r["reasons"][row["actor_status"]]+=1
                continue
            if arm=="DIRECT":
                recpath=current_path[u,arm]
            elif arm=="DYNAMIC":
                recpath=REPO/qualifier["rows"][u][arm]["writer_path"]
            else:
                prov=old["writer_provenance"][u]
                recpath=old_path[tuple(prov["physical"])] if "physical" in prov else REPO/prov["path"]
            rec=READ(recpath)
            require(rec["unit"]["root_id"] in pin["cards"] and READ(recpath.with_name("request.json"))==closed,
                    "Unknown donor or wire mismatch")
            response=receipt(str(recpath),closed,service)
            require(response["status"]=="OK","Closure receipt status changed")
            delivered=guarded_delivery(response["answer"],trace["permission_packet"],c["sources"])
            if delivered!=row["answer"]:
                r["reasons"]["render_mismatch"]+=1
                continue
            require(sha(delivered)==row["answer_sha256"],"Delivered digest mismatch")
            grades={t:native(c,row,t) for t in TRACKS}
            if not all(grades.values()):
                r["reasons"]["missing_grade/"+",".join(t for t in TRACKS if not grades[t])]+=1
            candidates.append({"arm":arm,"same":rec["unit"]["root_id"]==u,"record":str(recpath.resolve()),
                               "scores":points(c,row)})
        complete=[d for d in candidates if all(v is not None for v in d["scores"].values())]
        candidates=complete or candidates
        same=[d for d in candidates if d["same"]]
        if same:r["endpoints"]["physical_only"]=same[0]
        if same or candidates:r["endpoints"]["prefer_physical"]=(same or candidates)[0]
    require(len(cs)==151 and sum(r["active"] for r in cs)==89,"Wrong deployment allocation")
    return cs,cards,policies,service

def projected(path, sql, *bindings):
    with sqlite3.connect(":memory:") as db:
        return [json.loads(v) for v, in db.execute(sql,(path.read_bytes(),*bindings))]


def restore_estimates(cs,cards,service):
    active={r["uid"]:r for r in cs if r["active"]}
    ids=json.dumps(sorted(active))
    rows=projected(rel.OLD_ROWS,"""SELECT value FROM json_each(?) WHERE json_extract(value,'$.method')='RPR_PAPER_FULL'
                 AND json_extract(value,'$.uid') IN (SELECT value FROM json_each(?))""",ids)
    f=rel.OLD_ROWS.parent
    tasks=projected(f/"PUBLIC_TASKS.json","SELECT value FROM json_each(?) WHERE key IN (SELECT value FROM json_each(?))",ids)
    tasks={v["uid"]:rel.PublicTask(v["uid"],v["query"],tuple(rel.Memory(x["memory_id"],x["text"],
               tuple(map(tuple,x["ranges"]))) for x in v["memories"]),v["current_context"],tuple(v["fixed_facts"])) for v in tasks}
    require(set(tasks)==set(active)=={r["uid"] for r in rows} and len(rows)==len(active),"Missing logical first draw")
    paper={k:(REPO/"proposals/qamc_rpreasoner_paper"/(k+".md")).read_text() for k in ("mle","ipe")}
    require(all(READ(f/"FROZEN_METHODS.json")["rpr"][k]==p for k,p in paper.items()),"Prompt mismatch")
    formal,=projected(f/"PLAN.json","SELECT json_extract(?,'$.protocols.generation')")
    legacy,=projected(HERE.parent/"external_continuation_v2/PLAN.json","SELECT json_extract(?,'$.protocols.qwen')")
    count=Counter()
    services=Counter()
    for row in rows:
        u=row["uid"];c=cards[u];task=tasks[u]
        require(task.query==c["task"]["query"] and task.current_context==c["task"]["current_context"] and
                list(task.fixed_facts)==c["task"]["facts"] and
                [{"memory_id":m.memory_id,"text":m.text} for m in task.memories]==c["sources"],"Wrong public sources")
        wires=estimator_requests(task,paper)
        require(wires["mle"]["messages"][1:]==wires["ipe"]["messages"][1:] and
                {k:v for k,v in wires["mle"].items() if k!="messages"}==
                {k:v for k,v in wires["ipe"].items() if k!="messages"},"Different estimator inputs")
        for name,wire in wires.items():
            role="RPR_"+name.upper()
            require(wire["model"]=="qwen3.8-flash" and wire["max_tokens"]==8192 and wire["temperature"]==0 and
                    wire["messages"][0]["content"]==paper[name],"Unexpected estimator configuration")
            inherited=row.get("generation_origin")=="EXACT_FIXED_LEGACY_TRAJECTORY"
            proto=legacy if inherited else formal
            root=ROOT/"external_continuation_v2/qwen" if inherited else rel.OLD_DB.parent.parent
            method="RPR_PAPER" if inherited else "RPR_PAPER_FULL"
            unit=dict(protocol_sha256=sha(proto),root_id=u,method=method,stage=role,replicate=0)
            key=sampling_key(unit)
            saved=READ(root/"outputs"/(key+".json"))
            require(saved["unit"]==unit and saved["request_sha256"]==sha(wire) and saved["status"]=="OK"
                    and row["reader_statuses"][role]=="OK","First development estimator unavailable")
            answer=saved["response"]["answer"]
            if not inherited:
                require(row["reader_requests"][role]==wire and row["reader_responses"][role]==answer,"Logical receipt changed")
            if saved["origin"]=="EXACT_HISTORICAL_IMPORT":
                lineage=saved["cache_lineage"]["chosen"]
                require(lineage["body_sha256"]==sha(wire) and saved["response"]["finish_reason"]=="stop","Import mismatch")
                category="legacy_import" if inherited else "formal_import"
                # The development import contains the actual response. Never traverse a held-out source namespace.
                epoch="original_import_service_unverified"
            else:
                p=root/"execution/visible"/key/"record.json"
                rec=READ(p); epoch=rec["reference_config_sha256"]
                require(rec["unit"]==unit and receipt(str(p),wire,epoch)["answer"]==answer,"Physical return changed")
                category="legacy_physical" if inherited else "formal_physical"
            count[role+"/"+category]+=1
            services[role+"/"+epoch]+=1
            ranking=rankings(task,parse_object(answer))
            require(ranking=={x["memory_id"]:x[name+"_order"] for x in row["aggregation"]},"Saved ordering differs")
            active[u]["gate"][name.upper()]=all(x[0]!="C" for x in ranking.values())
        require(active[u]["gate"]["IPE"]==active[u]["previous_IPE_close"],"Historical IPE admission failed to reproduce")
    return {"counts":count,"services":services,"writer_service":service,"wire_model":"qwen3.8-flash",
            "max_tokens":8192,"temperature":0,"changed_message_index":0,
            "system_sha256":{k:sha(v) for k,v in paper.items()}}


def closes(r,arm):
    return r["active"] and (arm=="ALL" or (arm!="B2" and r["gate"][arm]))


def value(r,arm,t,mode):
    if not closes(r,arm):return r["opened"][t]
    return r["endpoints"].get(mode,{}).get("scores",{}).get(t)


def scores(cs,arm,mode):
    out={}
    for t in TRACKS:
        seen=[(r,y) for r in cs if (y:=value(r,arm,t,mode)) is not None]
        known=sum(y for r,y in seen)
        missing=sum(r["n"] for r in cs if value(r,arm,t,mode) is None)
        out[t]={"scored":capacity([r for r,y in seen]),"match":known,"bounds":[known,known+missing]}
    return out


def paired(cs,a,b,mode):
    out={}
    for t in TRACKS:
        lo=hi=observed=identical_unscored=0;seen=[]
        for r in cs:
            x=value(r,a,t,mode);y=value(r,b,t,mode)
            if x is not None and y is not None:
                seen.append(r);observed+=x-y
            elif closes(r,a)==closes(r,b):
                identical_unscored+=1
                continue
            lo+=(0 if x is None else x)-(r["n"] if y is None else y)
            hi+=(r["n"] if x is None else x)-(0 if y is None else y)
        out[t]={"scored":capacity(seen),"observed_difference":observed,"inherited_unknown_difference_zero":identical_unscored,
                "bounds":[lo,hi]}
    return out


def panel(cs,mode):
    arms=("B2","IPE","MLE","ALL")
    eligible=[r for r in cs if r["active"]]
    reachable=[r for r in eligible if mode in r["endpoints"] and all(value(r,a,t,mode) is not None for a in ("B2","ALL") for t in TRACKS)]
    joint=[r for r in cs if all(value(r,a,t,mode) is not None for a in arms for t in TRACKS)]
    res={"assigned":capacity(cs),"active":capacity(eligible),"inherited":capacity([r for r in cs if not r["active"]]),
         "common_active":capacity(reachable),"common_all":capacity(joint),"policies":{},"paired_bounds":{},
         "controls_on_reachable_active":{},"leave_one_source_group_out_IPE_minus_MLE":{},
         "decisions_active":{}, "physical_writers":{}}
    donors=defaultdict(list)
    for r in reachable:
        donors[r["endpoints"][mode]["record"]].append(r)
    res["physical_writers"]={"unique":len(donors),"used_across_groups":sum(len({r["group"] for r in rows})>1 for rows in donors.values()),
           "assignments_with_same_physical_uid":sum(r["endpoints"][mode]["same"] for r in reachable),
           "maximum_assignments_per_draw":max((len(rows) for rows in donors.values()),default=0)}
    for arm in arms:
        changed=[r for r in eligible if closes(r,arm)]
        res["policies"][arm]={"changed":capacity(changed),"withdrawn_visible_author_C":sum(r["C"] for r in changed),
              "changed_with_visible_author_C":sum(r["C"]>0 for r in changed),"assigned_scores":scores(cs,arm,mode),
              "common_scores":scores(joint,arm,mode),"changed_scores":scores(changed,arm,mode),
              "retained_scores":scores([r for r in cs if not closes(r,arm)],arm,mode)}
    for a,b in (("IPE","B2"),("MLE","B2"),("ALL","B2"),("IPE","MLE")):
        res["paired_bounds"][a+"-"+b]=paired(cs,a,b,mode)
    for i in (True,False):
        for m in (True,False):
            rr=[r for r in eligible if closes(r,"IPE")==i and closes(r,"MLE")==m]
            res["decisions_active"][f"IPE_{'close' if i else 'keep'}_MLE_{'close' if m else 'keep'}"]={
                **capacity(rr),"C":sum(r["C"] for r in rr),"ALL_minus_B2":paired(rr,"ALL","B2",mode)}
    for arm in ("IPE","MLE"):
        s,blocks=control([dict(r,selected=closes(r,arm)) for r in reachable],mode)
        s[arm]=s.pop("IPE")
        res["controls_on_reachable_active"][arm]={"scores":s,"blocks":{"/".join(k):{"tasks":len(rows),"slots":n,
                     "exchangeable":0<n<len(rows)} for k,(rows,n,_) in blocks.items()}}
    for t in TRACKS:
        d=[sum(value(r,"IPE",t,mode)-value(r,"MLE",t,mode) for r in reachable if r["group"]!=g)
           for g in sorted({r["group"] for r in reachable})]
        res["leave_one_source_group_out_IPE_minus_MLE"][t]={"groups":len(d),"min":min(d) if d else None,
                         "max":max(d) if d else None,"positive":sum(v>0 for v in d),"negative":sum(v<0 for v in d),"ties":d.count(0)}
    return res


def main():
    for p,h in PROTOCOLS.items():require(sha256((HERE/p).read_bytes()).hexdigest()==h,"Protocol changed")
    cs,cards,policies,service=dataset()
    provenance=restore_estimates(cs,cards,service)
    result={"protocols":PROTOCOLS,"new_calls":0,"estimator_evidence":provenance,"panels":{}}
    for k,rows in (("deployment",cs),("external_intersection",[r for r in cs if r["old"]])):
        result["panels"][k]={m:panel(rows,m) for m in MODES}
    result["exceptions"]=[]
    for r in cs:
        if r["old"]:continue
        u=r["uid"]
        result["exceptions"].append({"stratum":r["stratum"],"active":r["active"],"positions":r["n"],
           "same_language_learning_query":cards[u]["task"]["query"]==cards[next(v for v in cards if v.endswith('/implicit/115'))]["task"]["query"],
           "statuses":{a:policies[a][u]["actor_status"] for a in (DYNAMIC,STATIC,rel.ARM)},
           "B2":r["opened"],"exact_closure_scores":r["endpoints"].get("prefer_physical",{}).get("scores"),
           "gate_closes":r["gate"],"withdrawable_visible_author_C":r["C"],
           "already_canonical_closed":r.get("already_canonical_closed"),"direct_check":r.get("direct_check"),
           "canonical_closure_donor":{k:r["endpoints"]["prefer_physical"][k] for k in ("arm","same")} if r["endpoints"] else None})
    result["previous_examples"]={}
    for suffix,name in (("/implicit/034","student_food"),("/implicit/115","language_learning_registration"),("/implicit/117","language_learning_reading")):
        r=next(x for x in cs if x["uid"].endswith(suffix))
        result["previous_examples"][name]={"gate_closes":r["gate"],"B2":r["opened"],"closure":r["endpoints"]["prefer_physical"]["scores"],
                                            "withdrawable_visible_author_C":r["C"]}
    return result


if __name__=="__main__":
    sys.addaudithook(offline)
    def decimal(v):
        if isinstance(v,Fraction):return round(float(v),6)
        raise TypeError(type(v))
    print(json.dumps(main(),indent=2,sort_keys=True,default=decimal))
