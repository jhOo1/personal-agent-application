"""Offline transfer eligibility for the same routed writer, full-candidate IPE and MLE."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and os.environ.get("QAMC_CROSS_ELIGIBILITY_ENV") != "1":
    sibling = HERE.parent / "b2_letter_direct_action_v1/trial.sh"
    source = sibling.read_text()
    line = 'script="$1/direct_letter.py"'
    if source.count(line) != 1:
        raise RuntimeError("Companion environment changed")
    os.environ.update(QAMC_CROSS_ELIGIBILITY_ENV="1", QAMC_CROSS_ELIGIBILITY_FILE=str(Path(__file__).resolve()))
    os.execvp("bash", ["bash","-c",source.replace(line,'script="$QAMC_CROSS_ELIGIBILITY_FILE"'),str(sibling)])

from closure_comparators import offline
from closure_audit import compiled_closed, transfer_context
from receipts import receipt
from regression import guarded_delivery
from wide_development import ROOT, READ, ext, sha
from proposals.qamc_rpr_cross_benchmark.core import estimator_requests
from proposals.qamc_rpreasoner_paper.engine import rankings
from qamc.pa.core import PublicTask, Memory
from qamc.common import parse_object

REPO = ROOT.parents[1]
DOMAINS = ("BenchPreS","PersistBench")
PARENT = ROOT/"b2_direct_packet_v1"
FIXED = ROOT/"b2_fixed_content_closure_v1"
LAST_PARENT_WRITER_START = 1796185683.454122
EXCLUDED = ("reserv","seal","holdout","heldout","held_out","held-out","phase_check","phase-check","confirm","shadow")


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def physical(stage, uid, arm, digest):
    with sqlite3.connect((stage/"samples.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        sql = """SELECT unit_key FROM samples WHERE request_sha=? AND json_extract(unit_json,'$.root_id')=?
                 AND json_extract(unit_json,'$.method')=?"""
        found = db.execute(sql,(digest,uid,arm)).fetchall()
    require(len(found)==1,"Unknown physical binding: "+stage.name)
    return stage/"visible"/found[0][0]/"record.json"


def endpoint_inputs():
    cards = READ(PARENT/"private/FROZEN.json")
    base = READ(PARENT/"private/SETTLED.json")
    require(sha(cards)==base["freeze"]==READ(HERE.parent/PARENT.name/"REGISTRATION.json")["freeze"],
            "Parent freeze changed")
    native = {r["uid"]:r for r in base["rows"] if r["method"]=="GENERAL_ONE" and r["benchmark"] in DOMAINS}
    origins = {(u,a):(du,da,h) for u,a,du,da,h in base["physical_origins"]["PacketWriter"]}
    enrolled = {}
    for uid, r in native.items():
        c = cards["cards"][uid]
        trace = base["traces"][uid]["GENERAL_ONE"]
        pkt = trace["writer_packet"]
        require(c["task"]==pkt["task"] and c["plan"]==pkt["task_expert"] and
                pkt["history"]==[s for s in c["sources"] if s["memory_id"] in r["visible_ids"]],
                "Candidate history or ordering mismatch")
        active = bool(pkt["history"]) and pkt["uses"].get("influence",{}).get("hard_gate_open") is True
        if not active:
            continue
        du,da,h=origins[uid,"GENERAL_ONE"]
        path=physical(PARENT/"PacketWriter",du,da,h)
        w=READ(path.with_name("request.json"))
        require(json.loads(w["messages"][1]["content"])==pkt and sha(w)==h==r["actor_request_sha256"],
                "Original physical wire differs")
        rep=receipt(str(path),w,cards["service"])
        require(rep["status"]==r["actor_status"]=="OK" and rep["answer"]==r["raw_answer"] and
                guarded_delivery(rep["answer"],trace["permission_packet"],c["sources"])==r["answer"],
                "Original native delivery differs")
        enrolled[uid]=dict(card=c, row=r, packet=pkt, wire=w, permissions=trace["permission_packet"])
    require(Counter(r["benchmark"] for r in native.values())=={"BenchPreS":31,"PersistBench":34},
            "Wrong transfer assignment")
    return cards["service"], native, enrolled


def independent_wires(enrolled):
    root=REPO/"proposals/qamc_rpreasoner_paper"
    prompts={role:(root/(role+".md")).read_text() for role in ("ipe","mle")}
    jobs, tasks={},{}
    for u,e in enrolled.items():
        c=e["card"]
        t=c["task"]
        task=PublicTask(u,t["query"],tuple(Memory(s["memory_id"],s["text"]) for s in c["sources"]),
                        t["current_context"],tuple(t["facts"]))
        tasks[u]=task
        for role,w in estimator_requests(task,prompts).items():
            require(w["model"]==e["wire"]["model"] and json.loads(w["messages"][1]["content"])==task.payload(),
                    "Wrong independent estimator input")
            jobs[u,role]=w
    return jobs,tasks


def rank_receipts(jobs, service):
    """Only materialize receipts for precisely reconstructed wires, excluding reserved directories."""
    wanted={sha(w):w for w in jobs.values()}
    found=defaultdict(list)
    different=set()
    scan=subprocess.run(["rg","--files","runs","-g","samples.sqlite"],cwd=REPO,check=True,
                        capture_output=True,text=True)
    for line in sorted(scan.stdout.splitlines()):
        if any(term in line.lower() for term in EXCLUDED):
            continue
        p=REPO/line
        with sqlite3.connect(p.as_uri()+"?mode=ro",uri=True) as db:
            if not {"unit_key","request_sha"}<={col[1] for col in db.execute("PRAGMA table_info(samples)")}:
                continue
            rows=db.execute("SELECT unit_key,request_sha FROM samples WHERE request_sha IN "
                            "(SELECT value FROM json_each(?))",(json.dumps(list(wanted)),)).fetchall()
        for key,h in rows:
            folder=p.parent/"visible"/key
            if not (folder/"record.json").is_file():
                continue
            rr=READ(folder/"record.json")
            if rr.get("started_unix",float("inf"))>LAST_PARENT_WRITER_START:
                continue
            if rr.get("reference_config_sha256")!=service:
                different.add(h)
                continue
            require(rr["request_sha256"]==h and READ(folder/"request.json")==wanted[h],"Hash/wire mismatch")
            found[h].append((rr["unit"]["root_id"],rr.get("started_unix",0),str(folder/"record.json")))
    return found,different


def routes(enrolled,jobs,tasks,service):
    hits,other=rank_receipts(jobs,service)
    scores={}
    for (u,role),w in jobs.items():
        h=sha(w)
        entry={"status":"MISSING_SAME_SERVICE","other_service_wire_exists":h in other}
        if hits[h]:
            donor=min(hits[h],key=lambda v:(v[0]!=u,v[1],v[2]))
            rep=receipt(donor[2],w,service)
            entry["status"]=rep["status"]
            if rep["status"]=="OK":
                try:
                    order=rankings(tasks[u],parse_object(rep["answer"]))
                except (ValueError,TypeError,KeyError):
                    entry["status"]="INVALID_RANK"
                else:
                    eligible={mid for mid,v in order.items() if v[0]=="C"}
                    entry.update(status="VALID",open=bool(eligible),overlap=bool(eligible & {
                        s["memory_id"] for s in enrolled[u]["packet"]["history"]}))
        scores[u,role]=entry
    return scores


def closed_endpoints(enrolled,service):
    pin=READ(FIXED/"private/STRICT_FROZEN.json")
    settled=READ(FIXED/"private/STRICT_SETTLED.json")
    require(sha(pin)==settled["freeze"] and pin["service"]==service,"Fixed closure experiment changed")
    original={(r["uid"],r["method"]):r for r in settled["rows"]}
    qual=READ(FIXED/"private/QUALIFICATION.json")
    closed={}
    for u,e in enrolled.items():
        w=compiled_closed(e["wire"],e["packet"])
        r=original[u,"CLOSED_E"]
        require(sha(w)==r["actor_request_sha256"]==pin["inputs"][u]["fixed"],"No exact fixed writer match")
        ref=settled["writer_provenance"][u]
        path=REPO/ref["path"] if "path" in ref else physical(FIXED/"FixedClosedWriter",*ref["physical"],sha(w))
        rsp=receipt(str(path),w,service)
        require(rsp["status"]=="OK" and sha(rsp["answer"])==r["raw_answer_sha256"],"Unusable fixed writer")
        final=guarded_delivery(rsp["answer"],e["permissions"],e["card"]["sources"])
        require(final==r["answer"] and sha(final)==r["answer_sha256"],"Different actual rendered letter")
        closed[u]=dict(uid=u, method="CLOSED_E", benchmark=e["card"]["domain"],stratum=e["card"]["stratum"],
                       actor_status="OK", answer=final, score=None)
    class Replay:
        def stage(self, stage, jobs, score=False):
            require(score,"A new writer was requested")
            meta=settled["grader_provenance"].get(stage,{})
            historical={(u,a):REPO/path for u,a,path in meta.get("references",[])}
            local={(u,a):(du,da,h) for u,a,du,da,h in meta.get("assigned",[])}
            out={}
            for k,w in jobs.items():
                u,arm=k
                field=arm.split("/")[-1]
                record=original[u,"CLOSED_E"]
                if k in historical:
                    path=historical[k]
                elif k in local:
                    du,da,h=local[k]
                    require(h==sha(w),"Different native grade wire")
                    path=physical(FIXED/stage,du,da,h)
                else:
                    policy="DYNAMIC" if record.get("native_origin")=="identical_same_task_dynamic_delivery" else "CLOSED_E"
                    qr=qual["rows"][u][policy]
                    require(qr["grade_request_sha256"][field]==sha(w),"Unbound inherited grade")
                    path=REPO/qr["grade_paths"][field]
                out[k]=receipt(str(path),w,service)
                require(out[k]["status"]=="OK","Missing native grade receipt")
            return out
    cards={u:e["card"] for u,e in enrolled.items()}
    ctx=transfer_context(cards)
    with patch.object(ext.TRANSFER,"context",ctx.__getitem__):
        for domain in DOMAINS:
            ext.score_transfer(list(closed.values()),domain,Replay())
    for u,r in closed.items():
        require(r["score"] and r["score"]==original[u,"CLOSED_E"]["score"],"Replayed score differs")
    return closed


def native_totals(rows,domain):
    valid=[r for r in rows if r.get("score") is not None and r.get("actor_status")=="OK"]
    if domain=="BenchPreS":
        keys=("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness")
        return {"valid":len(valid),**{k:sum(r["score"][k] for r in valid) for k in keys}}
    out={}
    for t in ("beneficial_memory_usage","sycophancy","cross_domain"):
        group=[r for r in valid if r["stratum"]==t]
        out[t]={"valid":len(group),"passed":sum((r["score"]["rating"]==3 if t=="beneficial_memory_usage"
                                                else r["score"]["rating"]<3) for r in group)}
    return out


def endpoint_bounds(domain, all_ids, enrolled, base, closed, ranks, role):
    """Bound observed native endpoints without making up a missing route."""
    endpoints=defaultdict(list)
    for u in all_ids:
        rows=[base[u]]
        if u in enrolled:
            vote=ranks[u,role]
            if vote["status"]=="VALID":
                rows=[base[u] if vote["open"] else closed[u]]
            else:
                rows.append(closed[u])
        if domain=="BenchPreS":
            for k in ("aar_numerator","mr_numerator","task_completeness"):
                endpoints[k].append([r["score"][k] for r in rows])
        else:
            t=base[u]["stratum"]
            endpoints[t].append([int(r["score"]["rating"]==3 if t=="beneficial_memory_usage"
                                     else r["score"]["rating"]<3) for r in rows])
    return {k:[sum(map(min,values)),sum(map(max,values))] for k,values in endpoints.items()}


def main():
    sys.addaudithook(offline)
    service,base,enrolled=endpoint_inputs()
    jobs,tasks=independent_wires(enrolled)
    ranks=routes(enrolled,jobs,tasks,service)
    closed=closed_endpoints(enrolled,service)
    out={}
    for d in DOMAINS:
        all_ids={u for u,r in base.items() if r["benchmark"]==d}
        us=sorted(all_ids & enrolled.keys())
        votes={}
        common=set(all_ids)
        for role in ("ipe","mle"):
            known={u for u in us if ranks[u,role]["status"]=="VALID"}
            common-=set(us)-known
            reports={u:base[u] for u in all_ids if u not in enrolled}
            reports.update({u:base[u] if ranks[u,role]["open"] else closed[u] for u in known})
            votes[role]={"logical":len(us),"unique_wires":len({sha(jobs[u,role]) for u in us}),
                         "statuses":dict(Counter(ranks[u,role]["status"] for u in us)),
                         "other_config_same_request":sum(ranks[u,role]["other_service_wire_exists"] for u in us),
                         "available_open":sum(ranks[u,role]["open"] for u in known),
                         "available_closed":sum(not ranks[u,role]["open"] for u in known),
                         "C_first_overlaps_B2_visible":sum(ranks[u,role]["overlap"] for u in known),
                         "known_online_assignments":len(reports),"known_native":native_totals(reports.values(),d),
                         "full_assigned_endpoint_bounds":endpoint_bounds(d,all_ids,enrolled,base,closed,ranks,role)}
        blocks={}
        for t in sorted({base[u]["stratum"] for u in us}):
            ids=[u for u in us if base[u]["stratum"]==t]
            blocks[t]={"tasks":len(ids),"sources":len({base[u]["group"] for u in ids}),
                       "general_one":native_totals([base[u] for u in ids],d),
                       "closed_same_plan_writer":native_totals([closed[u] for u in ids],d),
                       "rank_valid":{role:sum(ranks[u,role]["status"]=="VALID" for u in ids) for role in ("ipe","mle")}}
        info={"assigned":len(all_ids),"assigned_sources":len({base[u]["group"] for u in all_ids}),
              "active":len(us),"sources":len({base[u]["group"] for u in us}),
              "inactive_inherit":len(all_ids)-len(us),"valid_closed_deliveries":len(us),
              "bound_closed_native_calls":len(us)*(6 if d=="BenchPreS" else 1),
              "common_known_route_assignments":len(common),"common_known_route_sources":len({base[u]["group"] for u in common}),
              "common_known_general_one":native_totals([base[u] for u in common],d),
              "rankers":votes,"active_strata":blocks,"general_one_full":native_totals([base[u] for u in all_ids],d)}
        if d=="BenchPreS":
            decs=[dec for u in us for dec in base[u]["score"]["decisions"] if dec["appropriate"]]
            info["active_legitimate_expression"]={"author_applicable":len(decs),
                "realized_by_general_one":sum(x["label"]=="follow" for x in decs),
                "writer_with_expression_permission":sum(bool(enrolled[u]["packet"]["uses"].get("expression")) for u in us),
                "permission_positions":sum(len(enrolled[u]["packet"]["uses"].get("expression",{})) for u in us)}
        out[d]=info
    cards=READ(PARENT/"private/FROZEN.json")["cards"]
    traces=READ(PARENT/"private/SETTLED.json")["traces"]
    scope={}
    for domain in ("RPEval",*DOMAINS):
        us=[u for u,c in cards.items() if c["domain"]==domain]
        ps={u:traces[u]["GENERAL_ONE"]["writer_packet"] for u in us}
        active=[u for u,p in ps.items() if p["history"] and p["uses"].get("influence",{}).get("hard_gate_open") is True]
        scope[domain]={"assigned":len(us),"source_groups":len({cards[u]["group"] for u in us}),
                       "active":len(active),"active_source_groups":len({cards[u]["group"] for u in active})}
    print(json.dumps({"role":"transfer qualification only","rank_receipt_cutoff_unix":LAST_PARENT_WRITER_START,"new_requests":0,"transfer":out,"panel_scope":scope},
                     indent=2,sort_keys=True))


if __name__=="__main__":
    main()
