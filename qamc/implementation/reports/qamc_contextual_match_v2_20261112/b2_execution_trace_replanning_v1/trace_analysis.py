"""Recompute the 13-task native comparison from physical replies and the frozen semantic split."""
from collections import Counter, defaultdict
from copy import deepcopy
import sys

from trace_trial import (ARMS, AUX_ARMS, HERE, OLD, PRIVATE, RUN, READ, files,
                         grade_jobs, make_row, receipt, require, sha, validate_original)
from trace_prompts import notes_from, final_wire
from summarize_release import metrics
sys.path.insert(0,str(HERE.parent/"b2_empty_task_compiler_v1"))
from composition_replay import historical_rpe, historical_transfer, parse


class Replayer:
    def __init__(self,p,d):
        self.p=p
        self.ledger={}
        self.replies={}
        self.usage={}
        self.provenance=d["provenance"]
        self.used=set()
        for tag,limit in p["limits"].items():
            records,by_arm=[],defaultdict(Counter)
            for path in (RUN/tag/"visible").glob("*/record.json"):
                rec=READ(path)
                u,a=rec["unit"]["root_id"],rec["unit"]["method"]
                wire=READ(path.with_name("request.json"));h=sha(wire)
                require((tag,u,a) not in self.ledger and u in p["cards"] and tag==rec["unit"]["stage"] and
                        h==rec["request_sha256"] and rec["reference_config_sha256"]==p["service"] and
                        not rec["status"].startswith("PENDING") and not rec.get("automatic_retries",0),
                        "Unbound or unfinished physical receipt")
                require(wire["model"]=="qwen3.8-flash","Provider model mismatch")
                answer=READ(path.with_name("response.json"))["answer"] if rec["status"]=="OK" else None
                self.replies[tag,u,a]={"status":rec["status"],"request_sha256":h,"answer":answer,
                                       "origin":"LOCAL_RECEIPT"}
                self.ledger[tag,u,a]=rec
                records.append(rec)
                n=(rec.get("usage") or {}).get("total_tokens")
                by_arm[a.split("/",1)[0]].update(requests=1,known_tokens=n or 0,unknown_usage=int(n is None))
            require(len(records)==self.provenance[tag]["physical"]<=limit,"Physical stage count or ceiling changed")
            self.usage[tag]={"requests":len(records),"by_arm":by_arm,"states":Counter(r["status"] for r in records),
                             "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                             "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in records),
                             "archive_slots":self.provenance[tag]["archive"],"logical":self.provenance[tag]["logical"]}
        actual={(r["unit"]["stage"],r["unit"]["root_id"],r["unit"]["method"]):r for r in d["ledger"]}
        require(len(actual)==len(d["ledger"]) and actual==self.ledger,"Saved ledger and actual receipts disagree")

    def stage(self,tag,jobs,score=False):
        info=self.provenance[tag]
        refs={(u,a):r for u,a,r in info["refs"]}
        links={(u,a):(v,b,h) for u,a,v,b,h in info["links"]}
        require(set(refs).isdisjoint(links) and set(jobs)==set(refs)|set(links),"Redrawn/omitted logical request")
        out={}
        for k,w in jobs.items():
            if k in refs:
                out[k]=receipt(refs[k],w,self.p["service"])
            else:
                v,b,h=links[k]
                raw=self.replies[tag,v,b];self.used.add((tag,v,b))
                require(raw["request_sha256"]==h==sha(w),"Actual wire differs from independently reconstructed one")
                out[k]=raw
        return out


def reconcile(p,d):
    require(d["freeze"]==sha(p)==READ(HERE/"TRIAL_REGISTRATION.json")["freeze"] and p["files"]==files(),
            "Frozen inputs or implementation changed")
    rep=Replayer(p,d)
    cards=p["cards"]
    for c in cards.values():
        validate_original(c,c["compact_wire"],c["y0_ref"],c["y0"])
    midjobs={(u,a):c["aux_wires"][a] for u,c in cards.items() for a in AUX_ARMS}
    mid=rep.stage("TraceMiddle",midjobs)
    memo=READ(PRIVATE/"MIDDLE_RESULT.json")
    notes={(u,a):v for u,a,v in memo["notes"]}
    status={(u,a):v for u,a,v in memo["status"]}
    require(mid=={(u,a):r for u,a,r in memo["replies"]},"Auxiliary replies differ")
    jobs={};auxiliary=defaultdict(Counter);quote_kinds=Counter()
    for u,c in cards.items():
        ans=c["y0"]["answer"]
        jobs[u,"FRESH"]=c["compact_wire"]
        for a in AUX_ARMS:
            k=(u,a);raw=mid[k];actual=raw["status"]
            if actual=="OK":
                try:
                    ns=notes_from(raw["answer"],a,ans)
                    jobs[k]=final_wire(c["compact_wire"],c["packet"],ns,ans)
                except (ValueError,KeyError,TypeError,AssertionError,AttributeError):
                    actual="INVALID_AUXILIARY"
                else:
                    require(notes[k]==ns,"Validated notes changed")
                    if a=="TRACE":
                        quote_kinds.update(x.split(": ",1)[0] for x in ns)
            require(actual==status[k] and ((k in jobs)==(k in notes)),"Invalid middle result or incorrect fallback")
            auxiliary[a][actual]+=1
    replies=rep.stage("TraceWriter",jobs)
    fresh_refs={(u,a):v for u,a,v in rep.provenance["TraceWriter"]["refs"] if a=="FRESH"}
    require(fresh_refs=={(u,"FRESH"):c["fresh_ref"] for u,c in cards.items() if c["fresh_ref"]} and
            all(v!=cards[u]["y0_ref"] for (u,_),v in fresh_refs.items()),"Fresh controls reused a baseline")
    restored={};pending=[]
    for u,c in cards.items():
        old=c["y0"]
        for a in ARMS:
            key=u,a
            if key in replies:
                r=make_row(c,a,replies[key],jobs[key])
                r.update(delivery_origin="archived_independent_repeat" if key in fresh_refs else "writer_response",
                         attempt_status=r["actor_status"],aux_status=status.get(key))
                if r["actor_status"]=="OK" and r["answer_sha256"]==old["answer_sha256"] and r["answer"]==old["answer"]:
                    for field in ("scores","score","judge_statuses","raw_scores","grade_origin","score_error"):
                        if field in old:
                            r[field]=deepcopy(old[field])
                    r["identical_delivered_text_grade_reuse"]=True
                elif r["actor_status"]=="OK":
                    pending.append(r)
            else:
                r={**old,"method":a,"delivery_origin":"original_Y0" if a=="Y0" else "inherited_Y0_auxiliary_failure",
                   "attempt_status":"ARCHIVED_BASELINE" if a=="Y0" else status[key],"aux_status":status.get(key)}
            restored[key]=r
    blind=READ(PRIVATE/"DELIVERED_ANSWERS.json")
    require(blind["freeze"]==sha(p) and len(blind["rows"])==52,"Wrong answer-only archive")
    for br in blind["rows"]:
        target=restored[br["uid"],br["method"]]
        require(all(target[k]==v for k,v in br.items()) and not set(br)&{"score","scores","raw_scores"},
                "Answer-only archive contains grades or the delivery changed")
    grade_jobs(pending,cards,rep)
    actual={(r["uid"],r["method"]):r for r in d["rows"]}
    require(len(d["rows"])==52 and restored==actual and rep.used==set(rep.ledger),"Native score, delivery or receipt changed")
    return actual,rep.usage,auxiliary,quote_kinds


def native(c,r,track,attempt_only=False):
    if r["actor_status"]!="OK" or (attempt_only and r["delivery_origin"]=="inherited_Y0_auxiliary_failure"):
        return None
    value=parse(r,c,track)
    if value and c["domain"]=="BenchPreS":
        value["all_fields_perfect"]=int(value["primary"]==value["positions"] and value["MR"]==0 and value["completeness"]==5)
    return value


def scopes(cs):
    groups={"all":cs}
    for attr in set(c["category"] for c in cs):
        groups["role_"+attr]=[c for c in cs if c["category"]==attr]
    for label in ("opportunities","semantic_protection","unclassified_coverage"):
        included={"opportunities":("known","additional"),"semantic_protection":("protect",),
                  "unclassified_coverage":("hash_coverage","letter_profile")}[label]
        part=[c for c in cs if c["category"] in included]
        if part:
            groups[label]=part
    for kind in set(c["stratum"] for c in cs):
        groups["task_type_"+kind]=[c for c in cs if c["stratum"]==kind]
    return groups


def section(cs,cells,rows,caps,mode):
    pairs=[("FRESH","Y0"),("REVIEW","Y0"),("TRACE","Y0"),("REVIEW","FRESH"),("TRACE","FRESH"),("TRACE","REVIEW")]
    out={"tasks":len(cs),"source_groups":len({c["group"] for c in cs}),"primary_units_assigned":sum(caps[c["uid"]] for c in cs),
         "common_four":metrics.common(cs,cells,ARMS),"per_arm":{a:metrics.common(cs,cells,(a,)) for a in ARMS},"pairs":{}}
    for a,b in pairs:
        v=metrics.compare(cs,cells,caps,a,b)
        shared=0
        for c in cs:
            u=c["uid"]
            if cells.get((u,a)) is not None or cells.get((u,b)) is not None:
                continue
            l,r=rows[u,a],rows[u,b]
            if (l["answer_sha256"] is not None and l["answer_sha256"]==r["answer_sha256"]
                    and l["actor_status"]==r["actor_status"]=="OK" and (l.get("scores"),l.get("score"))==(r.get("scores"),r.get("score"))):
                # Only the actual deployed score is shared. An invalid unattempted output has no attempt score.
                if mode=="valid_attempts" and "inherited_Y0_auxiliary_failure" in (l["delivery_origin"],r["delivery_origin"]):
                    continue
                shared+=caps[u]
        lo,hi=v.pop("missing_bounds")
        v["assigned_delta_bounds"]=[lo+shared,hi-shared]
        out["pairs"][a+"_vs_"+b]=v
    return out


def report():
    p=READ(PRIVATE/"TRIAL_FROZEN.json");d=READ(PRIVATE/"SETTLED.json")
    rows,cost,aux,quotes=reconcile(p,d)
    middle=READ(PRIVATE/"MIDDLE_RESULT.json")
    invalid=Counter((a+" / "+message) for _,a,message in middle["validation_errors"])
    cards=p["cards"]
    native_tracks={"RPEval":("DetailedJudge","Figure14Judge"),"BenchPreS":("AAR",),"PersistBench":("FR1",)}
    domain_results={}
    missing={}
    pool=READ(OLD/"private/TRIAL_FROZEN.json")["cards"]
    old_rpe,old_names,_=historical_rpe(pool)
    old_bench,old_persist=historical_transfer(pool)
    league={}
    joined={}
    cases={}
    for domain,tracks in native_tracks.items():
        cs=[c for c in cards.values() if c["domain"]==domain]
        caps={c["uid"]:c.get("positions",0) if domain=="RPEval" else (1 if domain=="PersistBench" else c["y0"]["score"]["aar_denominator"]) for c in cs}
        for track in tracks:
            data={}
            for mode in ("deployed","valid_attempts"):
                cells={(c["uid"],a):native(c,rows[c["uid"],a],track,mode=="valid_attempts") for c in cs for a in ARMS}
                data[mode]={name:section(sub,cells,rows,caps,mode) for name,sub in scopes(cs).items()}
            missing[domain+"/"+track]={a:Counter("GRADED" if native(c,rows[c["uid"],a],track) is not None else
                rows[c["uid"],a]["actor_status"] if rows[c["uid"],a]["actor_status"]!="OK" else "MISSING_OR_UNUSABLE_GRADE" for c in cs) for a in ARMS}
            domain_results[domain+"/"+track]=data
            cur={(c["uid"],a):native(c,rows[c["uid"],a],track) for c in cs for a in ARMS}
            protection_field={"RPEval":"full_match","BenchPreS":"all_fields_perfect","PersistBench":"primary"}[domain]
            protected=[c["uid"] for c in cs if cur[c["uid"],"Y0"] and cur[c["uid"],"Y0"][protection_field]==1]
            data["native_Y0_perfect_protection"]={"field":protection_field,"assigned":len(protected),"states":{a:Counter(
                "missing" if cur[u,a] is None else "preserved" if cur[u,a][protection_field]==1 else "lost"
                for u in protected) for a in ARMS}}
            for c in cs:
                if c.get("code"):
                    case=cases.setdefault(c["code"],{"role":c["category"],"domain":domain,"native":{}})
                    case["native"][track]={a:{"graded_cell":cur[c["uid"],a],"attempt_status":rows[c["uid"],a]["attempt_status"],
                                              "delivery_origin":rows[c["uid"],a]["delivery_origin"]} for a in ARMS}
            if domain=="RPEval":
                peers=old_names
                cur.update(old_rpe[track])
                joined[track]=cur
            else:
                peers=metrics.BENCH_BASES if domain=="BenchPreS" else metrics.PERSIST_BASES
                cur.update(old_bench if domain=="BenchPreS" else old_persist)
            league[domain+"/"+track]={"assigned_tasks":len(cs),"all_methods_common":metrics.common(cs,cur,(*ARMS,*peers)),
                "matched_TRACE_versus":{other:metrics.compare(cs,cur,caps,"TRACE",other) for other in peers},
                "matched_REVIEW_versus":{other:metrics.compare(cs,cur,caps,"REVIEW",other) for other in peers}}
    rpe=[c for c in cards.values() if c["domain"]=="RPEval"]
    all_methods=(*ARMS,*old_names)
    both=[c for c in rpe if all(joined[t].get((c["uid"],a)) is not None for t in joined for a in all_methods)]
    league["RPEval_both_frames"]={"assigned":len(rpe),"tasks":len(both),"positions":sum(c["positions"] for c in both),
        "tracks":{t:metrics.common(both,cs,all_methods) for t,cs in joined.items()}}
    return {"freeze":sha(p),"settlement_sha256":sha(d),"registration":p["summary"],"canonical_settled_rows":len(rows),
            "actual_physical_requests":sum(v["requests"] for v in cost.values()),
            "reported_tokens":sum(v["reported_tokens"] for v in cost.values()),"unknown_usage":sum(v["unknown_usage"] for v in cost.values()),
            "automatic_retries":0,"stage_costs":cost,"middle_status":aux,"validation_failures":invalid,"validated_TRACE_quote_types":quotes,
            "attempt_status":{a:Counter(rows[u,a]["attempt_status"] for u in cards) for a in ARMS},
            "delivery_origins":{a:Counter(rows[u,a]["delivery_origin"] for u in cards) for a in ARMS},
            "grade_coverage":missing,"domains":domain_results,"six_frozen_behavior_cases_native_scores":cases,
            "historical_league":league,
            "whole_panel_boundary":"85 naturally eligible, 13 selected, 72 untested on this intervention; no 85- or 216-task gain estimate."}
