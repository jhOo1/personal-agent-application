"""Replay the preregistered same-writer closure controls without dispatch."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROTOCOL = "20452c2abae4350b44628bd51831efcc993a550e8ffee74bc094a83a6b6ee3a3"
if __name__ == "__main__" and not os.environ.get("QAMC_DISAGREEMENT_ENV"):
    launcher = (HERE/"trial.sh").read_text()
    before = 'script="$1/released_comparison.py"'
    if launcher.count(before) != 1:
        raise ValueError("Historical environment launcher changed")
    os.environ["QAMC_DISAGREEMENT_ENV"] = "1"
    os.execvp("bash", ["bash","-c",launcher.replace(before,'script="$1/DISAGREEMENT_CONTROL.py"'),
                        str(HERE/"trial.sh"),*sys.argv[1:]])

from count_gap import (READ, ROOT, REPO, DYNAMIC, STATIC, TRACKS, rel, gather, native, require, sha,
                       offline, compiled_closed, receipt, guarded_delivery, labels_for, keyed, read, physical)

STRATA = ("all_A","B_only","contains_C")
BLOCKS = tuple((a,b) for a in ("one_C","many_C") for b in ("1-2","3-4","5+"))
MODES = ("prefer_physical","physical_only")


def capacity(cases):
    return {"tasks":len(cases),"groups":len({r["group"] for r in cases}),
            "positions":sum(r["n"] for r in cases)}


def dataset():
    require(sha256((HERE/"DISAGREEMENT_CONTROL_PROTOCOL.md").read_bytes()).hexdigest()==PROTOCOL,"Protocol changed")
    service,cards,policies,_ = gather()
    external = READ(rel.SETTLED)
    require(external["freeze"]==sha(READ(rel.PIN))==READ(HERE/"REGISTRATION.json")["freeze"],"External panel changed")
    policies[rel.ARM] = {r["uid"]:r for r in external["rows"]}
    # COUNT was complete on all 151. Recheck the old published four-way reference solely to bind the original intersection.
    require(READ(HERE/"TERMINAL_APPENDIX.json")["panels"]["all_151"]["joint"]["DIET_COUNT"]["common_both_tracks"]
            =={"tasks":148,"groups":35,"positions":809},"Original cohort changed")
    eligible = [u for u,c in cards.items() if all(native(c,policies[a][u],t) for a in (DYNAMIC,STATIC,rel.ARM) for t in TRACKS)]
    require(len(eligible)==148 and sum(cards[u]["positions"] for u in eligible)==809,"Wrong 148-task intersection")
    pin = READ(rel.static.PARENT/"private/FROZEN.json")
    done = READ(rel.static.PARENT/"private/SETTLED.json")
    old = read("b2_fixed_content_closure_v1","STRICT_SETTLED")
    oldpin = read("b2_fixed_content_closure_v1","STRICT_FROZEN")
    qualifier = read("b2_fixed_content_closure_v1","QUALIFICATION")
    require(done["freeze"]==sha(pin) and old["freeze"]==sha(oldpin) and service==oldpin["service"]==pin["service"],
            "Unbound closure or General-One trial")
    labels = labels_for(cards,qualifier)
    direct = keyed(done["rows"],eligible)
    fixed = keyed(old["rows"],eligible)
    path_by_unit = physical(rel.static.PARENT,done,"PacketWriter")
    current_path = {(u,a):path_by_unit[du,da] for u,a,du,da,h in done["physical_origins"]["PacketWriter"]}
    old_path = physical(ROOT/"b2_fixed_content_closure_v1",old,"FixedClosedWriter")
    ipe = read("ipe_admitted_generalist_v1","FROZEN")["selected"]
    cs=[]
    for u in eligible:
        c=cards[u]
        trace=done["traces"][u][DYNAMIC]
        packet=trace["writer_packet"]
        if trace["proposal_packet"]["uses"].get("influence",{}).get("hard_gate_open") is not True or not packet["history"]:
            continue
        actual=direct[u,DYNAMIC]
        path=current_path[u,DYNAMIC]
        wire=READ(path.with_name("request.json"))
        require(sha(wire)==actual["actor_request_sha256"] and json.loads(wire["messages"][1]["content"])==packet and
                packet["history"]==[s for s in c["sources"] if s["memory_id"] in actual["visible_ids"]],
                "Open request or source order changed")
        raw=receipt(str(path),wire,service)
        require(raw["status"]=="OK" and guarded_delivery(raw["answer"],trace["permission_packet"],c["sources"])==actual["answer"],
                "Open delivery changed")
        closed=compiled_closed(wire,packet)
        votes=list(packet["uses"]["influence"]["positions"].values()).count("C")
        nvisible=len(packet["history"])
        require(votes>0 and nvisible>0,"Unrecognized open input")
        visible_labels=[labels[u][int(s["memory_id"][1:])] for s in packet["history"]]
        r={"uid":u,"group":c["group"],"stratum":c["stratum"],"n":c["positions"],
           "selected":ipe[u]=="NATIVE","block":("one_C" if votes==1 else "many_C",
                                            "1-2" if nvisible<=2 else "3-4" if nvisible<=4 else "5+"),
           "opened":{t:native(c,actual,t)["primary"] for t in TRACKS},"C":visible_labels.count("C"),
           "endpoints":{},"reasons":Counter()}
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
                continue
            candidates.append({"arm":arm,"same":rec["unit"]["root_id"]==u,"record":str(recpath.resolve()),
                               "scores":{t:grades[t]["primary"] for t in TRACKS}})
        same=[d for d in candidates if d["same"]]
        if same:r["endpoints"]["physical_only"]=same[0]
        if same or candidates:r["endpoints"]["prefer_physical"]=(same or candidates)[0]
        cs.append(r)
    require(len(cs)==87 and sum(r["selected"] for r in cs)==18,"Disagreement population changed")
    return cs


def gain(r,t,mode):
    return r["endpoints"][mode]["scores"][t]-r["opened"][t]


def control(cs,mode):
    selected=sum(r["selected"] for r in cs)
    # For an empty eligible subset the sample also has zero slots.
    p_uniform=Fraction(selected,len(cs)) if cs else Fraction(0)
    blocks={}
    for key in BLOCKS:
        members=[r for r in cs if r["block"]==key]
        slots=sum(r["selected"] for r in members)
        blocks[key]=(members,slots,Fraction(slots,len(members)) if members else Fraction(0))
    weights=lambda r:(int(r["selected"]),p_uniform,blocks[r["block"]][2],1,0)
    policies=("IPE","random_count","random_matched","close_all","keep_all")
    result={}
    for i,p in enumerate(policies):
        result[p]={"closed_tasks":sum(weights(r)[i] for r in cs),
                   "visible_author_C_withdrawn":sum(weights(r)[i]*r["C"] for r in cs),
                   "tasks_with_visible_C_closed":sum(weights(r)[i]*(r["C"]>0) for r in cs),
                   "tracks":{},"by_stratum":{}}
        for t in TRACKS:
            delta=sum(weights(r)[i]*gain(r,t,mode) for r in cs)
            result[p]["tracks"][t]={"delta":delta,"match":sum(r["opened"][t] for r in cs)+delta}
        for s in STRATA:
            subset=[r for r in cs if r["stratum"]==s]
            result[p]["by_stratum"][s]={**capacity(subset),"closed_tasks":sum(weights(r)[i] for r in subset),
                                        "tracks":{t:sum(weights(r)[i]*gain(r,t,mode) for r in subset) for t in TRACKS}}
    return result,blocks


def scope(cs,mode):
    reachable=[r for r in cs if mode in r["endpoints"]]
    open_only=[r for r in cs if mode not in r["endpoints"]]
    score,blocks=control(reachable,mode)
    part={}
    for flag,label in ((True,"IPE_selected"),(False,"remaining")):
        members=[r for r in cs if r["selected"]==flag]
        ok=[r for r in reachable if r["selected"]==flag]
        missing=[r for r in open_only if r["selected"]==flag]
        part[label]={"assigned":capacity(members),"paired":capacity(ok),"missing":capacity(missing),
                     "same_physical_writers":sum(r["endpoints"][mode]["same"] for r in ok),
                     "closure_by_donor":Counter(r["endpoints"][mode]["arm"] for r in ok),
                     "missing_with_logical_cross_uid":sum("prefer_physical" in r["endpoints"] for r in missing),
                     "other_missing_reason_counts_over_three_donor_candidates":sum((r["reasons"] for r in missing
                         if "prefer_physical" not in r["endpoints"]),Counter()),
                     "opened":{t:sum(r["opened"][t] for r in ok) for t in TRACKS},
                     "closed":{t:sum(r["endpoints"][mode]["scores"][t] for r in ok) for t in TRACKS}}
    groups=sorted({r["group"] for r in reachable})
    leave=defaultdict(list)
    for group in groups:
        retained=[r for r in reachable if r["group"]!=group]
        alternatives,_=control(retained,mode)
        for alternative in ("random_count","random_matched","close_all","keep_all"):
            for t in TRACKS:
                leave[alternative,t].append(alternatives["IPE"]["tracks"][t]["delta"]-
                                            alternatives[alternative]["tracks"][t]["delta"])
    def distribution(values):
        return {"deletions":len(values),"min":min(values),"max":max(values),
                "positive":sum(v>0 for v in values),"zero":values.count(0),"negative":sum(v<0 for v in values)}
    donors=defaultdict(list)
    for r in reachable:
        donors[r["endpoints"][mode]["record"]].append(r["group"])
    report={"unique_physical_closure_draws":len(donors),
            "max_assignments_to_one_physical_draw":max((len(v) for v in donors.values()),default=0),
            "physical_draws_used_in_more_than_one_source_group":sum(len(set(v))>1 for v in donors.values()),
            "reachable":capacity(reachable),"assigned":capacity(cs),"by_selection":part,"policies":score,
            "exchangeable_slots":sum(k for members,k,_ in blocks.values() if 0<k<len(members)),
            "exchangeable_tasks":sum(len(members) for members,k,_ in blocks.values() if 0<k<len(members)),
            "blocks":{},"leave_one_source_out_IPE_minus":{p:{t:distribution(leave[p,t]) for t in TRACKS}
                           for p in ("random_count","random_matched","close_all","keep_all")}}
    for key,(members,k,p) in blocks.items():
        report["blocks"]["/".join(key)]={**capacity(members),"assigned_before_coverage":capacity([r for r in cs if r["block"]==key]),
                                         "slots":k,"exchangeable":0<k<len(members),
                                         "IPE_gain":{t:sum(gain(r,t,mode) for r in members if r["selected"]) for t in TRACKS},
                                         "random_expected_gain":{t:p*sum(gain(r,t,mode) for r in members) for t in TRACKS}}
    report["all_assigned_delta_bounds"]={}
    for p in ("IPE","close_all"):
        miss=[r for r in open_only if p=="close_all" or r["selected"]]
        report["all_assigned_delta_bounds"][p]={}
        for t in TRACKS:
            d=score[p]["tracks"][t]["delta"]
            report["all_assigned_delta_bounds"][p][t]=[d-sum(r["opened"][t] for r in miss),
                                                       d+sum(r["n"]-r["opened"][t] for r in miss)]
    return report


def main():
    cs=dataset()
    out={m:scope(cs,m) for m in MODES}
    baseline=READ(HERE/"COUNT_GAP.json")["counterfactual_closure"]
    for m in MODES:
        part=out[m]["by_selection"]["IPE_selected"]
        for t in TRACKS:
            old=baseline[m]["paired"]["tracks"][t]
            require((part["opened"][t],part["closed"][t])==(old["general"],old["other"]),
                    "Previously exposed 18-task check did not reproduce")
    return {"protocol_sha256":PROTOCOL,"new_requests":0,"assigned":capacity(cs),"modes":out,
            "numeric_output":"Expectations calculated as exact rational numbers, displayed to six decimals."}

if __name__=="__main__":
    sys.addaudithook(offline)
    def decimal(value):
        if isinstance(value,Fraction):
            return round(float(value),6)
        raise TypeError(f"Unsupported public field {type(value)}")
    print(json.dumps(main(),indent=2,sort_keys=True,default=decimal))
