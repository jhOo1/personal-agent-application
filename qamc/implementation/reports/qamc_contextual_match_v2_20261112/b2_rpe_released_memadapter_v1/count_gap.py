"""Offline decomposition of General-One versus conditional COUNT on the published 148 cases."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import os
import sys

HERE=Path(__file__).resolve().parent
if __name__=="__main__" and not os.environ.get("QAMC_COUNT_GAP_ENV"):
    launcher=(HERE/"trial.sh").read_text()
    old='script="$1/released_comparison.py"'
    if launcher.count(old)!=1: raise ValueError("Environment launcher changed")
    os.environ["QAMC_COUNT_GAP_ENV"]="1"
    os.execvp("bash",["bash","-c",launcher.replace(old,'script="$1/count_gap.py"'),str(HERE/"trial.sh"),*sys.argv[1:]])

from terminal_appendix import (READ, ROOT, REPO, DYNAMIC, STATIC, TRACKS, rel, gather, references,
                               native, require, sha, offline)
from closure_audit import compiled_closed
from receipts import receipt
from regression import guarded_delivery
from proposals.qamc_protocol_alignment.sampling import sampling_key
from closure_bounds import labels_for


def read(study, name):
    return READ(ROOT/study/"private"/(name+".json"))


def keyed(rows, ids):
    return {(r["uid"],r["method"]):r for r in rows if r["uid"] in ids}


def physical(run,settled,stage):
    return {(r["unit"]["root_id"],r["unit"]["method"]):run/stage/"visible"/sampling_key(r["unit"])/"record.json"
            for r in settled["ledger"] if r["unit"]["stage"]==stage}


def total(us,cards,table,other="DIET_COUNT"):
    out={"tasks":len(us),"groups":len({cards[u]["group"] for u in us}),
         "positions":sum(cards[u]["positions"] for u in us),"tracks":{}}
    for t in TRACKS:
        x=[table[t][u,DYNAMIC]["primary"] for u in us]
        y=[table[t][u,other]["primary"] for u in us]
        out["tracks"][t]={"general":sum(x),"other":sum(y),"other_minus_general":sum(y)-sum(x),
                          "other_win_tie_loss":dict(Counter("win" if b>a else "loss" if b<a else "tie" for a,b in zip(x,y)))}
    return out


def parts(us,cards,table,groups):
    split=defaultdict(list)
    for u in us:split[groups[u]].append(u)
    return {key:total(members,cards,table) for key,members in sorted(split.items())}


def audit():
    service,cards,policies,_=gather()
    table,_=references(cards,service)
    new=READ(rel.SETTLED)
    require(new["freeze"]==sha(READ(rel.PIN))==READ(HERE/"REGISTRATION.json")["freeze"],"Wrong external panel")
    policies[rel.ARM]={r["uid"]:r for r in new["rows"]}
    for a in (DYNAMIC,STATIC,rel.ARM):
        for u,r in policies[a].items():
            for t in TRACKS:table[t][u,a]=native(cards[u],r,t)
    us=[u for u in cards if all(table[t].get((u,a)) for t in TRACKS for a in (DYNAMIC,STATIC,rel.ARM,"DIET_COUNT"))]
    cohort=total(us,cards,table)
    published=READ(HERE/"TERMINAL_APPENDIX.json")["panels"]["all_151"]["joint"]["DIET_COUNT"]
    require((cohort["tasks"],cohort["positions"],*[cohort["tracks"][t]["other_minus_general"] for t in TRACKS])
            ==(148,809,63,45) and all(cohort[k]==v for k,v in published["common_both_tracks"].items()),
            "Published four-way common cohort changed")
    for t in TRACKS:
        values=published["scores"][t]["on_common_both_tracks"]["values"]
        require([cohort["tracks"][t]["general"],cohort["positions"]]==values[DYNAMIC]["Match"] and
                [cohort["tracks"][t]["other"],cohort["positions"]]==values["DIET_COUNT"]["Match"],
                "Published track or comparison changed")
    src=read("b2_direct_packet_v1","SETTLED")
    direct_rows=keyed(src["rows"],us)
    direct_paths=physical(rel.static.PARENT,src,"PacketWriter")
    direct_link={(u,a):direct_paths[du,da] for u,a,du,da,h in src["physical_origins"]["PacketWriter"]}
    spec=read("ipe_admitted_generalist_v1","FROZEN")["selected"]
    factor=read("admitted_writer_factor_v1","FROZEN")["jobs"]
    diet=read("diet_habit_action_expert_v1","FROZEN")["jobs"]
    factorrow=keyed(read("admitted_writer_factor_v1","SETTLED")["rows"],us)
    dietrow=keyed(read("diet_habit_action_expert_v1","SETTLED")["rows"],us)
    sb={};gb={};eq={};special_wires={};gw={};sources={}
    for u in us:
        trace=src["traces"][u][DYNAMIC]
        row=policies[DYNAMIC][u]
        path=direct_link[u,DYNAMIC]
        wire=READ(path.with_name("request.json")); pkt=json.loads(wire["messages"][1]["content"])
        r=receipt(str(path),wire,service)
        require(sha(wire)==row["actor_request_sha256"] and pkt==trace["writer_packet"] and
                r["status"]=="OK" and guarded_delivery(r["answer"],trace["permission_packet"],cards[u]["sources"])==row["answer"],
                "General-One wire, delivery or provenance changed")
        gw[u]=wire
        sources[u]=[s["memory_id"] for s in pkt["history"]]
        require(sources[u]==row["visible_ids"],"Visibility differs from actual writer")
        gate=trace["proposal_packet"]["uses"].get("influence",{}).get("hard_gate_open")
        gb[u]=("open" if gate is True else "closed" if gate is False else "absent")+("/visible" if sources[u] else "/empty")
        if spec[u]=="NATIVE":
            sb[u]="upstream_closed"
        elif u not in factor:
            require(spec[u]=="G_SHORT","Unrecognized IPE admission")
            sb[u]="open_empty_recovery"
        else:
            sb[u]="open_COUNT" if u in diet else "open_COMPACT"
            sw=diet[u]["COUNT"] if u in diet else factor[u]["COMPACT"]
            sr=(dietrow if u in diet else factorrow)[u,"COUNT" if u in diet else "COMPACT"]
            require(sha(sw)==sr["actor_request_sha256"],"Historical writer changed")
            hist=json.loads(sw["messages"][1]["content"])["history"]
            eq[u]="same_user_bytes" if sw["messages"][1:]==wire["messages"][1:] else (
                "same_raw_sources_other_packet_change" if hist==pkt["history"] else "changed_raw_sources")
            special_wires[u]=(sw,wire)
    active=[u for u in us if u in eq]
    focus=[u for u in us if gb[u]=="open/visible" and sb[u]=="upstream_closed"]
    require(len(focus)==18,"Mismatched disagreement panel")
    strict=read("b2_fixed_content_closure_v1","STRICT_SETTLED")
    strictpin=read("b2_fixed_content_closure_v1","STRICT_FROZEN")
    qualification=read("b2_fixed_content_closure_v1","QUALIFICATION")
    require(strict["freeze"]==sha(strictpin) and strictpin["service"]==service,"Different closure trial")
    oldrows=keyed(strict["rows"],us)
    sphysical=physical(ROOT/"b2_fixed_content_closure_v1",strict,"FixedClosedWriter")
    withdrawal=keyed(read("b2_withdrawal_actions_v1","SETTLED")["rows"],us)
    empty=keyed(read("b2_empty_task_compiler_v1","SETTLED")["rows"],us)
    schema=Counter(); found=defaultdict(dict); attribution=Counter()
    labels=labels_for(cards,qualification)
    example_keys={"c14bd850a5374fd175d6abcadee8d357fec448d38d629a3f5b9fc45524ae1707":"student_food",
                  "33b0d22f891d1ad1ca961018745b0dae2bb3d9eef59a5c44811e1365eeadfe81":"wedding_language"}
    examples={}
    def add(u,mode,option):
        if mode not in found[u]:
            found[u][mode]=option
    for u in focus:
        trace=src["traces"][u][DYNAMIC]
        closed=compiled_closed(gw[u],trace["writer_packet"]); h=sha(closed)
        pos=trace["writer_packet"]["uses"]["influence"]["positions"]
        for mid in sources[u]:
            role=labels[u][int(mid[1:])] if not isinstance(labels[u],dict) else labels[u][mid]
            attribution["visible_author_"+role]+=1
            if pos.get(mid)=="C": attribution["necessary_vote_author_"+role]+=1
        for study,arm,records in (("direct","DIRECT",direct_rows),("fixed","CLOSED_E",oldrows),
                                  ("fixed","DYNAMIC",oldrows)):
            row=records[u,arm]
            if row["actor_request_sha256"]!=h or row["actor_status"]!="OK":continue
            if study=="direct": path=direct_link[u,arm]
            elif arm=="DYNAMIC":path=REPO/qualification["rows"][u][arm]["writer_path"]
            else:
                ref=strict["writer_provenance"][u]
                path=sphysical[tuple(ref["physical"])] if "physical" in ref else REPO/ref["path"]
            rec=READ(path); reply=receipt(str(path),closed,service)
            require(READ(path.with_name("request.json"))==closed and reply["status"]=="OK","Wrong physical closure")
            delivered=guarded_delivery(reply["answer"],trace["permission_packet"],cards[u]["sources"])
            if row["answer"]!=delivered:continue
            require(row["answer_sha256"]==sha(delivered),"Answer digest mismatch")
            vals={t:native(cards[u],row,t) for t in TRACKS}
            if not all(vals.values()):continue
            same=rec["unit"]["root_id"]==u
            schema[study+"/"+arm+"/exact_assigned"]+=1
            schema[study+"/"+arm+"/physical_same_uid"]+=same
            data=(study+"/"+arm,same,vals,delivered)
            add(u,"logical_first",data)
            if same:add(u,"physical_only",data)
        for name,rows in (("withdrawal",withdrawal),("empty_task",empty)):
            for (key,arm),row in rows.items():
                if key!=u:continue
                schema[name+"/"+arm+"/assigned"]+=1
                same=row["actor_request_sha256"]==h
                schema[name+"/"+arm+"/exact_wire"]+=same
                if same:
                    schema[name+"/"+arm+"/"+row["actor_status"]]+=1
                    if name=="empty_task" and arm=="INCUMBENT":
                        prior=oldrows[u,"DYNAMIC"]
                        schema["empty_incumbent_same_dynamic_delivery_and_scores"]+=all(row.get(k)==prior.get(k) for k in
                            ("actor_request_sha256","actor_status","answer_sha256","answer","scores"))
    for u in focus:
        if "logical_first" in found[u]:
            found[u]["prefer_physical"]=found[u].get("physical_only",found[u]["logical_first"])
    contrast={}
    for mode in ("logical_first","physical_only","prefer_physical"):
        hits=[u for u in focus if mode in found[u]]
        for u in hits:
            for t in TRACKS:table[t][u,"FORCED_CLOSE"]=found[u][mode][2][t]
        contrast[mode]={"paired":total(hits,cards,table,"FORCED_CLOSE"),"missing_tasks":len(focus)-len(hits),
                        "missing_positions":sum(cards[u]["positions"] for u in focus if u not in hits),
                        "physical_donor_same_uid":sum(found[u][mode][1] for u in hits),
                        "chosen_paths":Counter(found[u][mode][0] for u in hits),
                        "per_stratum":{s:total([u for u in hits if cards[u]["stratum"]==s],cards,table,"FORCED_CLOSE")
                                       for s in ("all_A","B_only","contains_C")}}
    for u in focus:
        if sha(u) not in example_keys:continue
        path,same,vals,_=found[u]["prefer_physical"]
        require(same and path=="fixed/CLOSED_E","Example no longer binds a same-UID physical closure")
        examples[example_keys[sha(u)]]={
            "positions":cards[u]["positions"],"author_roles":dict(Counter(labels[u])),
            "scores":{t:{"general":table[t][u,DYNAMIC]["primary"],"closed_same_writer":vals[t]["primary"],
                         "specialist":table[t][u,"DIET_COUNT"]["primary"]} for t in TRACKS}}
    require(len(examples)==2,"Bound examples missing")
    result={"assigned_development":151,"common":cohort,"COUNT_branch":parts(us,cards,table,sb),
            "General_One_branch":parts(us,cards,table,gb),
            "cross":parts(us,cards,table,{u:sb[u]+"/"+gb[u] for u in us}),
            "specialist_branch_by_stratum":parts(us,cards,table,{u:sb[u]+"/"+cards[u]["stratum"] for u in us}),
            "open_specialist_user_packet":parts(active,cards,table,eq),"focus":total(focus,cards,table),
            "focus_stratum":parts(focus,cards,table,{u:cards[u]["stratum"] for u in focus}),
            "focus_author":attribution,"counterfactual_archive":schema,"counterfactual_closure":contrast,
            "open_specialist_same_system":sum(a["messages"][0]==b["messages"][0] for a,b in special_wires.values()),
            "archive_arm_order":["direct/DIRECT","fixed/CLOSED_E","fixed/DYNAMIC"],"examples":examples,"new_requests":0}
    return result

if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(audit(),indent=2,ensure_ascii=False,sort_keys=True))
