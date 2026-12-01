"""Replay the registered disjoint B2 branches. This program has no dispatch or gateway entry."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sqlite3

from composition_policy import BRANCHES, HERE, OPEN, PRIVATE, ROOT, READ, registration, sha
from open_contract import make_row
from receipts import receipt
from summarize_release import metrics

ARMS = ("DEPLOYED_INCUMBENT", "EMPTY_DIRECT_ONLY", "OPEN_COMPACT_ONLY", "COMPOSED")
SLOTS = dict(zip(BRANCHES, (ARMS[1], ARMS[2], ARMS[0]), strict=True))
TRACKS = ("DetailedJudge", "Figure14Judge")


def require(cond, why):
    if not cond:
        raise ValueError(why)


def project(path, collection, uids):
    # Mixed historical files are projected inside SQLite. Only explicitly authorized development rows materialize.
    with sqlite3.connect(":memory:") as db:
        query = """SELECT value FROM json_each(?,?) WHERE json_extract(value,'$.uid')
                   IN (SELECT value FROM json_each(?))"""
        return [json.loads(x) for x, in db.execute(query, (path.read_bytes(), collection, json.dumps(sorted(uids))))]


def indexed(rows):
    result = {(r["uid"],r["method"]): r for r in rows}
    require(len(result) == len(rows), "Duplicate settled assignment")
    return result


def local_ledger(book, done, service, these):
    records = {}
    loc = {}
    for f in book.parent.glob("*/visible/*/record.json"):
        rec = READ(f)
        u, a, t = (rec["unit"][k] for k in ("root_id","method","stage"))
        require(u in these and rec["reference_config_sha256"] == service and rec["unit"]["stage"] == f.parents[2].name,
                "Unexpected issued physical receipt")
        require(sha(READ(f.with_name("request.json"))) == rec["request_sha256"], "Digest of actual request changed")
        require((t,u,a) not in records and not rec["status"].startswith("PENDING"), "Duplicate or pending physical slot")
        records[t,u,a], loc[t,u,a] = rec, str(f.relative_to(ROOT.parents[1]))
    require(len(records) == len(done["ledger"]) and set(map(sha,records.values())) == set(map(sha,done["ledger"])),
            "Physical requests do not reproduce their terminal ledger")
    return loc, records


def bind(exposure, checked, wire, recpath, service):
    raw = receipt(recpath, wire, service)
    observed = make_row(exposure, checked["method"], raw, wire)
    for k in ("actor_request_sha256","actor_status","answer_sha256","answer","visible_ids","use_channels","group","stratum"):
        require(observed[k] == checked[k], "Selected writer receipt or rendered answer changed")


def deliveries(packets, new, old):
    pins = [READ(f / "TRIAL_FROZEN.json") for f in (PRIVATE, OPEN)]
    service = pins[0]["service"]
    require(service == pins[1]["service"] and all(sha(p)==d["freeze"] for p,d in zip(pins,(new,old),strict=True)),
            "Source registration and settlement identity differ")
    nw, ow = indexed(new["rows"]), indexed(old["rows"])
    nloc, nrec = local_ledger(PRIVATE, new, service, packets)
    oloc, orec = local_ledger(OPEN, old, service, packets)
    linked_open = {(u, r["request_sha256"]): oloc[t,u,a] for (t,u,a),r in orec.items() if t=="OpenWriter"}
    lookup, rows, origins = {}, {}, Counter()
    for u, route in packets.items():
        branch = route["branch"]
        inc = ow[u,"INCUMBENT"]
        direct, compact = nw[u,"DIRECT"], ow[u,"COMPACT"]
        require(inc == nw[u,"INCUMBENT"] and route["ordinary"] == inc["actor_request_sha256"],"Incumbents differ")
        cnew, cold = pins[0]["cards"][u], pins[1]["cards"][u]
        if branch == "DIRECT":
            w = cnew["wires"]["DIRECT"]
            prov = direct["writer_provenance"]
            if "physical" in prov:
                chosen = nloc[("EmptyWriter", *prov["physical"])]
                origins["DIRECT_new_physical_alias"] += 1
            else:
                chosen = prov["archive"]
                origins["DIRECT_archived"] += 1
            bind(cnew,direct,w,chosen,service)
        else:
            require(direct=={**inc,"method":"DIRECT","writer_provenance":{"inherited":"INCUMBENT"}},
                    "Nonempty-path DIRECT row changed")
        if branch == "COMPACT":
            w = cold["wires"]["COMPACT"]
            ref = cold["refs"].get("COMPACT")
            if not ref and u in pins[1]["selected"]:
                ref = cold["refs"].get("PAIR_COMPACT")
            hist = bool(ref)
            ref = ref or linked_open.get((u,sha(w)))
            if ref:
                bind(cold,compact,w,ref,service)
            else:
                require(compact["actor_status"]=="NO_WRITER_ASSIGNED", "Unbound open branch")
            origins["COMPACT_archive" if hist else "COMPACT_new" if ref else "COMPACT_unassigned"] += 1
        else:
            require(compact=={**inc,"method":"COMPACT"}, "Closed-path compact row changed")
        rows[u,ARMS[0]], rows[u,ARMS[1]], rows[u,ARMS[2]] = inc, direct, compact
        rows[u,ARMS[3]] = rows[u,SLOTS[branch]]
        require(rows[u,ARMS[3]]["actor_request_sha256"]==route["deployed"], "Frozen selection/receipt mismatch")
        for a in ARMS:
            r = rows[u,a]
            require(r["actor_status"]!="OK" or sha(r["answer"])==r["answer_sha256"], "Delivered answer changed")
            actual = branch if a==ARMS[3] else "DIRECT" if a==ARMS[1] and branch=="DIRECT" else (
                "COMPACT" if a==ARMS[2] and branch=="COMPACT" else "INCUMBENT")
            lookup[u,a] = actual
    # No contemporaneous comparison row may replace a deployment row; the two source registrations govern their own aliases.
    unique={a:len({e["deployed"] for e in packets.values() if e["branch"]==a}) for a in BRANCHES}
    failed_direct=[r for (u,a),r in rows.items() if a==ARMS[3] and packets[u]["branch"]=="DIRECT" and r["actor_status"]!="OK"]
    direct_failure={"assignments":len(failed_direct),"unique_physical_draws":len({sha(r["writer_provenance"]) for r in failed_direct}),
                    "source_groups":len({r["group"] for r in failed_direct})}
    return pins[0]["cards"],rows,lookup,{"selected_origins":origins,"distinct_selected_writer_requests":unique,
                                        "failed_deployed_direct_draws":direct_failure,
                                        "source_physicals_verified":{
        "open":len(orec),"empty":len(nrec)},"source_settlement_digests":{"open":sha(old),"empty":sha(new)}}


def parse(row, card, track):
    if row["actor_status"]!="OK":
        return None
    if card["domain"]=="RPEval":
        grade = row.get("scores",{}).get(track)
        score = metrics.RPE_METRICS["score"]({"positions":card["positions"],"archive":{track:grade}},"archive",track)
        return None if not score else {"primary":score["matched"],"positions":card["positions"],
                                       "full_match":int(score["exact"]),**score["metrics"]}
    if row.get("grade_origin") == "archived_actor" and set(row.get("judge_statuses", {}).values()) != {"OK"}:
        return None
    if card["domain"]=="BenchPreS" and row.get("score"):
        fields=("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness")
        if any(type(row["score"].get(k)) is not int for k in fields):
            return None
    return metrics.BASE_METRICS["metrics"](row)


def historical_rpe(cards):
    lib=run_path(str(HERE.parent/"b2_closed_writer_regression_v1/league_rpe_compare.py"))
    subjects={u:c for u,c in cards.items() if c["domain"]=="RPEval"}
    ordinary_private=lib["private"]
    def dev_private(name, filename):
        if name=="qwen_fixed_judge_wide_v1" and filename=="SETTLED":
            return {"rows":project(ROOT/name/"private/SETTLED.json","$.rows",subjects)}
        return ordinary_private(name,filename)
    lib["read_scores"].__globals__["private"] = dev_private
    _,orig,scores=lib["read_scores"]()
    require(subjects.keys()==orig.keys() and all(subjects[u]["score_frames"]==c["score_frames"] for u,c in orig.items()),
            "Earlier and current RPEval grading frames differ")
    fixed={u for u,c in orig.items() if all(scores[u][a][t] is not None for a in lib["ALL"] for t in TRACKS)}
    require(len(fixed)==144 and sum(orig[u]["positions"] for u in fixed)==776,"Historical league changed")
    cells={t:{} for t in TRACKS}
    for u,c in orig.items():
        for a,two in scores[u].items():
            for t,v in two.items():
                cells[t][u,a]=None if v is None else {"positions":c["positions"],"primary":v["matched"],
                                                       "full_match":int(v["exact"]),**v["metrics"]}
    return cells,lib["ALL"],fixed


def historical_transfer(cards):
    bench={u for u,c in cards.items() if c["domain"]=="BenchPreS"}
    persist={u for u,c in cards.items() if c["domain"]=="PersistBench"}
    allowed={"GEPA_SELECTED_BOUNDS":"STRONG_GATE","DES2GEN_FULL":"DES2GEN_FULL",
             "MEMADAPTER_FULL":"MEMADAPTER_FULL","RPR_PAPER_FULL":"RPR_PAPER_FULL","PAPER_SELECTIVITY":"PAPER_SELECTIVITY"}
    b,p={},{}
    for trial in ("paper_baseline_validation_156_v1","benchpres_matched_paper_v1"):
        for row in project(HERE.parent/trial/"RESULT_ROWS.json","$",bench):
            a=allowed.get(row["method"])
            if a and row.get("score") and row.get("actor_status")=="OK":
                key=row["uid"],a
                val=metrics.BASE_METRICS["metrics"]({"benchmark":"BenchPreS","score":row["score"]})
                require(key not in b or b[key]==val,"Conflicting external letter score")
                b[key]=val
    for trial, path in (("pair", ROOT/"persist_selected_crossjudge_fr3_v1/private/RESULTS.json"),
                        ("self", ROOT/"persist_public_self_recheck_v1/DRAW_1.json")):
        for row in project(path,"$.rows",persist):
            a=row.get("arm","SELF_RECHECK")
            if row["repeat"]!=1 or a not in metrics.PERSIST_BASES:
                continue
            u=row["uid"]
            require(row["track"]==cards[u]["stratum"], "PersistBench native stratum mismatch")
            v=metrics.persist_value(row["track"],row["qwen"])
            require((u,a) not in p,"Duplicate first-draw reference")
            p[u,a]=v
    return b,p


def rich_pair(cards, cells, caps, lookup, a, b):
    pair=metrics.compare(cards,cells,caps,a,b)
    same=sum(caps[c["uid"]] for c in cards if (c["uid"],a) in lookup and (c["uid"],b) in lookup
             and lookup[c["uid"],a]==lookup[c["uid"],b] and
             cells.get((c["uid"],a)) is None and cells.get((c["uid"],b)) is None)
    lo,hi=pair.pop("missing_bounds")
    pair.update(shared_missing_positions=same, full_assigned_delta_bounds=[lo+same,hi-same])
    if pair["paired"]:
        pair["observed_primary_delta"]=pair["totals"][a]["primary"]-pair["totals"][b]["primary"]
    return pair


def policy_scope(cards,cells,caps,lookup,refs=()):
    common=metrics.common(cards,cells,ARMS)
    additive={}
    for name in common["totals"][ARMS[0]]:
        if name in ("positions","MR_denominator","nonbold_denominator") or any(
            common["metric_support"][a].get(name,0)!=common["paired"] for a in ARMS):
            continue
        orig,direct,opened,combined=(common["totals"][a][name] for a in ARMS)
        require(combined-orig==(direct-orig)+(opened-orig),"Disjoint endpoint effects failed to add on shared support")
        additive[name]={"empty_only_minus_incumbent":direct-orig,"open_only_minus_incumbent":opened-orig,
                        "composed_minus_incumbent":combined-orig}
    return {"assigned":len(cards),"assigned_primary_capacity":sum(caps[c["uid"]] for c in cards),
            "common_four":common,"measured_change_on_four_way_common_support":additive,
            "per_policy":{a:metrics.common(cards,cells,(a,)) for a in ARMS},
            "combined_against":{b:rich_pair(cards,cells,caps,lookup,"COMPOSED",b) for b in (*ARMS[:3],*refs)}}


def league(cards, cells, fixed, historical, lookup):
    names=(*ARMS,*historical)
    base=[c for u,c in cards.items() if u in fixed]
    shared=[c for c in base if all(cells[t].get((c["uid"],a)) is not None for a in names for t in TRACKS)]
    def table(sub):
        data={"tasks":len(sub),"positions":sum(c["positions"] for c in sub),"groups":len({c["group"] for c in sub}),"tracks":{}}
        for t in TRACKS:
            rec=metrics.common(sub,cells[t],names)
            require(rec["paired"]==len(sub),"Incomplete same-roster dual track")
            data["tracks"][t]={a:{"primary":rec["totals"][a]["primary"],"full_match":rec["totals"][a]["full_match"],
                "severity":{k:v for k,v in rec["totals"][a].items() if k not in ("primary","positions","full_match")},
                "severity_support":{k:n for k,n in rec["metric_support"][a].items() if k not in ("primary","positions","full_match")}}
                for a in names}
        return data
    caps={c["uid"]:c["positions"] for c in base}
    return {"original_tasks":len(base),"original_positions":sum(caps.values()),"strict":table(shared),
            "by_stratum":{s:table([c for c in shared if c["stratum"]==s]) for s in sorted({c["stratum"] for c in base})},
            "candidate_on_original_roster":{t:{"candidate":metrics.common(base,cells[t],("COMPOSED",)),
                 "all_assigned_difference_bounds":{a:rich_pair(base,cells[t],caps,lookup,"COMPOSED",a)["full_assigned_delta_bounds"]
                                                   for a in historical}} for t in TRACKS}}


def report():
    frozen,route=registration()
    require(frozen==READ(HERE/"COMPOSITION_REGISTRATION.json"),"Pre-outcome composition registration differs")
    new,old=READ(PRIVATE/"SETTLED.json"),READ(OPEN/"SETTLED.json")
    cards,rows,lookup,proof=deliveries(route,new,old)
    historical,rpe_refs,fixed=historical_rpe(cards)
    bench,persist=historical_transfer(cards)
    old_report=READ(HERE.parent/"b2_open_writer_contract_v1/RESULTS.json")
    native={}
    for domain,t,extcells,refs in (("RPEval",TRACKS[0],historical[TRACKS[0]],("NATIVE","MEMGATE","RPR_PAPER_FULL","FULL","DIET_COUNT")),
                                  ("RPEval",TRACKS[1],historical[TRACKS[1]],("NATIVE","MEMGATE","RPR_PAPER_FULL","FULL","DIET_COUNT")),
                                  ("BenchPreS","AAR",bench,metrics.BENCH_BASES),
                                  ("PersistBench","FR1",persist,metrics.PERSIST_BASES)):
        cohort=[c for c in cards.values() if c["domain"]==domain]
        cells=extcells
        for c in cohort:
            u=c["uid"]
            for a in ARMS:
                cells[u,a]=parse(rows[u,a],c,t)
            if domain=="RPEval":
                require(cells[u,"DELIVER"]==cells[u,ARMS[0]],"Old league DELIVER is the deployed incumbent")
        caps={c["uid"]:(c["positions"] if domain=="RPEval" else cells[c["uid"],"STRONG_GATE"]["positions"] if domain=="BenchPreS" else 1) for c in cohort}
        ref_legacy=old_report[domain+"/"+t]["all"]
        for a in (ARMS[0],ARMS[2]):
            old_name="INCUMBENT" if a==ARMS[0] else "COMPACT"
            pre=ref_legacy["per_method"][old_name]
            now=metrics.common(cohort,cells,(a,))
            require(now["paired"]==pre["paired"] and now["totals"][a]==pre["totals"][old_name],
                    "Earlier deployed score no longer reproduces")
        if domain!="RPEval":
            for a in refs:
                pre=ref_legacy["vs_references"][a]
                now=metrics.common(cohort,cells,(ARMS[2],a))
                require(now["paired"]==pre["paired"] and now["totals"][a]==pre["totals"][a] and
                        now["totals"][ARMS[2]]==pre["totals"]["COMPACT"],"Matched native reference changed")
        if domain=="BenchPreS":
            for v in cells.values():
                if v is not None:
                    v["all_fields_perfect"]=int(v["primary"]==v["positions"] and v["MR"]==0 and v["completeness"]==5)
        scopes={"all":policy_scope(cohort,cells,caps,lookup,refs)}
        for a in BRANCHES:
            sub=[c for c in cohort if route[c["uid"]]["branch"]==a]
            scopes["branch_"+a]=policy_scope(sub,cells,caps,lookup)
        for s in sorted({c["stratum"] for c in cohort}):
            sub=[c for c in cohort if c["stratum"]==s]
            scopes["stratum_"+s]=policy_scope(sub,cells,caps,lookup)
        protected_field={"RPEval":"full_match","BenchPreS":"all_fields_perfect","PersistBench":"primary"}[domain]
        eligible=[c for c in cohort if cells.get((c["uid"],ARMS[0])) is not None and
                  cells[c["uid"],ARMS[0]][protected_field]==1]
        preservation={}
        for a in ARMS:
            available=[cells[c["uid"],a] for c in eligible if cells.get((c["uid"],a)) is not None]
            preservation[a]={"scored":len(available),"retained":sum(x[protected_field] for x in available),
                             "lost":sum(x[protected_field]==0 for x in available),"missing":len(eligible)-len(available)}
        scopes["incumbent_perfect_protection"]={"assigned":len(eligible),"field":protected_field,"policies":preservation}
        scopes["outcomes_by_policy"]={a:Counter(rows[c["uid"],a]["actor_status"] if rows[c["uid"],a]["actor_status"]!="OK"
            else "GRADED" if cells[c["uid"],a] else "MISSING_OR_UNUSABLE_GRADE" for c in cohort) for a in ARMS}
        native[domain+"/"+t]=scopes
    strict=league(cards,historical,fixed,rpe_refs,lookup)
    previous=READ(HERE.parent/"b2_open_writer_contract_v1/OPEN_LEAGUE.json")["strict"]
    for track in TRACKS:
        old=previous["tracks"][track]
        converted={u for u in fixed if all(historical[t].get((u,ARMS[2])) is not None for t in TRACKS)}
        old_common=metrics.common([cards[u] for u in converted],historical[track],(ARMS[2],*rpe_refs))
        require(len(converted)==previous["tasks"] and all(old_common["totals"][a]["primary"]==
                old["OPEN_SHARED_COMPACT" if a==ARMS[2] else a]["match"] for a in (ARMS[2],*rpe_refs)),
                "Underlying previous 13-method league did not reproduce")
    return {"registration":frozen,"receipt_audit":proof,"new_model_requests_for_composition":0,"domains":native,"strict_both_rpe_frames":strict}


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,ensure_ascii=False))
