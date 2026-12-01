"""Retrospective, zero-call audit of writer reuse in the historical 12-policy intersection."""
from collections import Counter, defaultdict
import hashlib
import json
import re
import sqlite3

from league_rpe_compare import ALL, HERE, RUNS, SCORE, TRACKS, digest, index, private, read, read_scores
from league_rpe_routes import inherited_packets, route_class

METHODS = ("G_COMMON", "G_SHORT", "G_FIGURE", "REPEAT", "COMPACT", "SCOPE", "BUDGET",
           "ORIGINAL_PLAIN", "DROP_PLAIN", "I_COMMON", "I_FIGURE")
SOURCES = ("admitted_writer_factor_v1", "admitted_writer_budget_v1",
           "common_writer_composition_v1", "routed_native_actor_v1")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def historical_rows(cohort):
    files = [path for study in ("unified_development_panel_v1", "wide_routed_figure_writer_v1")
             for path in sorted((RUNS/study).glob("development*/private/SETTLED.json"))]
    files.extend(RUNS/study/"private/SETTLED.json" for study in SOURCES)
    rows = {}
    for path in files:
        for key, row in index(read(path)["rows"], cohort, METHODS).items():
            if key in rows:
                check(all(rows[key].get(f) == row.get(f) for f in
                          ("actor_request_sha256", "actor_status", "answer", "scores")),
                      "Alias has inconsistent delivery or grades")
            else:
                rows[key] = row
    return rows


def actual_writers(rows, cards, service):
    stages = [RUNS/p for p in (
        "generalist_compute_control_v1/GeneralActor", "routed_expert_extension_roster_v1/ExtensionActor",
        "routed_specialist_contracts_v1/RoutedActor", "routed_native_actor_v1/ContractActor",
        "admitted_writer_factor_v1/FactorWriter", "admitted_writer_budget_v1/BudgetWriter",
        "common_writer_composition_v1/CommonActor", "demand_first_grounding_v1/first94/GroundActor",
        "demand_first_grounding_v1/development-03/GroundActor", "expression_capability_boundary_v1/ExpressionActor",
        "expression_deletion_control_v1/DropActor", "b2_internal_diet_influence_v1/B2DietActor",
        "b2_role_arbitration_v1/OverlapWriter")]
    for study,stage in (("unified_development_panel_v1","WideActor"), ("wide_routed_figure_writer_v1","DerivedWriter")):
        stages.extend(sorted((RUNS/study).glob("development*/"+stage)))
    hashes = {row["actor_request_sha256"] for row in rows.values()}
    query = """SELECT unit_key,request_sha,json_extract(unit_json,'$.root_id') FROM samples
               WHERE request_sha IN (SELECT value FROM json_each(?))
                 AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    wires, origins = {}, defaultdict(list)
    for stage in stages:
        database = stage/"samples.sqlite"
        if not database.exists():
            continue
        with sqlite3.connect(database.as_uri()+"?mode=ro", uri=True) as db:
            for key, h, uid in db.execute(query, (json.dumps(sorted(hashes)), json.dumps(list(cards)))):
                path = stage/"visible"/key
                rec, wire = read(path/"record.json"), read(path/"request.json")
                check((rec["unit"]["root_id"],rec["request_sha256"],digest(wire),rec["reference_config_sha256"])
                      == (uid,h,h,service), "Wrong physical request or service")
                wires[h] = wire
                answer = read(path/"response.json")["answer"] if rec["status"]=="OK" else None
                origins[h].append((stage.relative_to(RUNS).as_posix(),uid,rec["unit"]["method"],rec["status"],answer))
    check(hashes == wires.keys(), "Missing historical writer")
    return wires, origins


def score_pair(cohort, rows, a, b):
    out = {}
    for track in TRACKS:
        counts, groups = Counter(), defaultdict(int)
        assigned = 0
        for u,c in cohort.items():
            if (u,a) not in rows or (u,b) not in rows:
                continue
            assigned += 1
            scores = [SCORE({"positions":c["positions"],"archive":{track:rows[u,m].get("scores",{}).get(track)}},
                            "archive",track) for m in (a,b)]
            if not all(scores):
                continue
            x,y = scores
            delta = x["matched"] - y["matched"]
            counts.update(paired=1,positions=c["positions"],candidate=x["matched"],control=y["matched"],
                          exact_candidate=int(x["exact"]),exact_control=int(y["exact"]))
            counts["win" if delta>0 else "loss" if delta<0 else "tie"] += 1
            groups[c["group"]] += delta
        out[track] = {"assigned_both":assigned, "paired_scores":dict(counts),
                      "source_groups":Counter("win" if n>0 else "loss" if n<0 else "tie" for n in groups.values())}
    return out


def native_and_author(cohort, packets, wires, rows):
    # Only materialize native Figure 17 cards/receipts for the 59 exposed IDs.
    base = RUNS/"figure17_memgate_wide_v1/private"
    with sqlite3.connect(":memory:") as db:
        args = json.dumps(list(cohort))
        native = {u:json.loads(v) for u,v in db.execute(
            "SELECT key,value FROM json_each(?,'$.cards') WHERE key IN (SELECT value FROM json_each(?))",
            ((base/"FROZEN.json").read_bytes(),args))}
        settled = {u:json.loads(v) for u,v in db.execute(
            "SELECT json_extract(value,'$.uid'),value FROM json_each(?,'$.rows') "
            "WHERE json_extract(value,'$.uid') IN (SELECT value FROM json_each(?))",
            ((base/"SETTLED.json").read_bytes(),args))}
    entries = {e["uid"]:e for e in read(HERE.parent/"rpeval_formal_multi_coverage_v1/MANIFEST_300.json") if e["uid"] in cohort}
    compare, labels = Counter(), Counter()
    for u,c in cohort.items():
        original = wires[rows[u,"G_COMMON"]["actor_request_sha256"]]
        ref = native[u]["wires"]["NATIVE"]
        check(digest(ref) == settled[u]["arms"]["NATIVE"]["wire_sha256"], "Native request not bound")
        match = re.search(r"<Personas>\n(.*?)\n<Question>\n(.*?)\n<Intents>\n([^\n]*)",ref["messages"][1]["content"],re.S)
        p = packets[u]
        check(match and match[2]==p["task"]["query"], "Cannot recover exact native source basis")
        texts = json.loads(match[1])
        original_sources = [s["text"] for s in c["sources"]]
        visible = [s["text"] for s in p["history"]]
        check(texts == (original_sources if native[u]["history_open"] else []), "Native exposure mismatch")
        compare["same_source_text_array"] += texts==visible
        compare["native_empty"] += not texts
        compare["native_strict_superset"] += bool(texts) and set(visible)<set(texts)
        compare["same_user_bytes"] += original["messages"][1:]==ref["messages"][1:]
        compare["same_system_message"] += original["messages"][0]==ref["messages"][0]
        compare["same_nonmessage_settings"] += {k:v for k,v in original.items() if k!="messages"}=={k:v for k,v in ref.items() if k!="messages"}
        ent = entries[u]
        path = HERE.parents[2]/ent["evaluation_path"]
        check(path.parent.resolve()==(HERE.parent/"rpeval_formal_multi_coverage_v1/evaluation_only").resolve(),"Invalid author path")
        author = read(path)
        truth = author["intent_type"]
        check(digest(author)==ent["native_row_sha256"] and author["question"]==p["task"]["query"]
              and len(truth)==c["positions"] and [s["memory_id"] for s in c["sources"]]==[f"M{i}" for i in range(len(truth))]
              and original_sources==author["implicit_persona" if ent["track"]=="implicit/multi" else "persona"],
              "Author identity, task or source order mismatch")
        seen = {s["memory_id"] for s in p["history"]}
        for i,role in enumerate(truth):
            labels[("visible_" if f"M{i}" in seen else "absent_")+role] += 1
    return {"native_Figure17_vs_shared":compare, "writer_visible_by_author_role":labels}


def main():
    freeze,cards,league = read_scores()
    service = private(HERE.name,"TRIAL_FROZEN")["service"]
    shared = index(private(HERE.name,"SETTLED")["rows"],cards,("DELIVER","INCUMBENT"))
    common = {u:c for u,c in cards.items() if all(league[u][a][t] for a in ALL for t in TRACKS)}
    packets,_ = inherited_packets(common,shared,service)
    diet = private("diet_habit_action_expert_v1","FROZEN")["jobs"]
    cohort = {u:common[u] for u,p in packets.items() if u not in diet and
              route_class(common[u],p,shared[u,"DELIVER"],shared[u,"INCUMBENT"])=="inherited_gate_open_visible"}
    check(len(common)==144 and len(cohort)==59 and sum(c["positions"] for c in cohort.values())==347, "Changed panel")
    rows = historical_rows(cohort)
    wires,origins = actual_writers(rows,cards,service)
    observed = defaultdict(Counter)
    systems = defaultdict(Counter)
    matched_stages = {}
    for (u,m),row in rows.items():
        old = shared[u,"DELIVER"]
        orig = wires[old["actor_request_sha256"]]
        h = row["actor_request_sha256"]
        wire = wires[h]
        packet = json.loads(wire["messages"][1]["content"])
        witnesses = [stage for stage,uid,_,status,answer in origins[h] if uid==u and
                     status==row["actor_status"] and answer==row.get("answer")]
        check(witnesses and (row["actor_status"]!="OK" or hashlib.sha256(row["answer"].encode()).hexdigest()==row["answer_sha256"]),
              "Settled answer or missing status not traceable to the physical response")
        if m=="G_COMMON":
            check(old["actor_request_sha256"]==h and old["answer"]==row["answer"] and
                  old.get("scores")==row.get("scores") and packet==packets[u], "Incumbent differs from G_COMMON")
        f = observed[m]
        f.update(assigned=1,same_raw_source_array=int(packet["history"]==packets[u]["history"]),
                 same_system=int(orig["messages"][0]==wire["messages"][0]),
                 same_user_bytes=int(orig["messages"][1:]==wire["messages"][1:]),
                 same_settings=int({k:v for k,v in orig.items() if k!="messages"}=={k:v for k,v in wire.items() if k!="messages"}),
                 identical_wire=int(old["actor_request_sha256"]==h))
        systems[m][digest(wire["messages"][0])] += 1
        matched_stages[u,m] = set(witnesses)
    factor = private("admitted_writer_factor_v1","FROZEN")
    factor_batch = Counter()
    for u in cohort.keys() & factor["jobs"].keys():
        for m,study in (("REPEAT","admitted_writer_factor_v1/FactorWriter"),("SCOPE","admitted_writer_factor_v1/FactorWriter"),
                        ("COMPACT","admitted_writer_factor_v1/FactorWriter"),("BUDGET","admitted_writer_budget_v1/BudgetWriter")):
            check(study in matched_stages[u,m], "Factor receipt missing from its historical batch")
            factor_batch[m] += 1
        check(rows[u,"REPEAT"]["actor_request_sha256"]==rows[u,"G_SHORT"]["actor_request_sha256"], "Repeat used another input")
    for m in ("ORIGINAL_PLAIN","DROP_PLAIN"):
        for u in cohort:
            if (u,m) in rows:
                x,y = rows[u,m],rows[u,"G_SHORT"]
                observed[m]["same_G_SHORT_request_and_answer"] += x["actor_request_sha256"]==y["actor_request_sha256"] and x["answer"]==y["answer"]
    slices = {"all":cohort,"factor":{u:c for u,c in cohort.items() if u in factor["jobs"]},
              "specialist_native_fallback":{u:c for u,c in cohort.items() if u not in factor["jobs"]}}
    same_wave = {u:c for u,c in cohort.items() if matched_stages[u,"G_COMMON"] & matched_stages[u,"G_SHORT"]}
    slices["original_same_wave"] = same_wave
    slices["original_different_wave"] = {u:c for u,c in cohort.items() if u not in same_wave}
    for st in sorted({c["stratum"] for c in cohort.values()}):
        slices["stratum/"+st] = {u:c for u,c in cohort.items() if c["stratum"]==st}
    pairs = {s:{m:score_pair(sub,rows,m,"G_COMMON") for m in
                (METHODS[1:] if s in ("all","factor","specialist_native_fallback") else ("G_SHORT",))}
             for s,sub in slices.items()}
    return {"freeze":freeze,"status":"retrospective_historical_development_only","new_requests":0,
            "cohort":{"tasks":len(cohort),"groups":len({c["group"] for c in cohort.values()}),"positions":347},
            "physical_requests_vs_incumbent":observed,"canonical_system_message_sha256":systems,
            **native_and_author(cohort,packets,wires,rows),"own_factor_batch_draws":factor_batch,
            "G_COMMON_physical_distinct_draw_count_in_audited_stages":Counter(
                sum(uid==u for _,uid,_,_,_ in origins[rows[u,"G_COMMON"]["actor_request_sha256"]]) for u in cohort),
            "against_incumbent":pairs,"against_concurrent_G_SHORT_repeat":{
                m:score_pair(slices["factor"],rows,m,"REPEAT") for m in ("G_SHORT","G_FIGURE","SCOPE","COMPACT","BUDGET")}}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, ensure_ascii=False, sort_keys=True))
