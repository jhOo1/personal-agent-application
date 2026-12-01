"""Recompute the historical RPEval league on the exact original development roster."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
HISTORICAL = HERE.parent/"b2_closed_writer_regression_v1"
sys.path.insert(0,str(HISTORICAL))
import league_rpe_compare as old

PRIVATE = old.RUNS/HERE.name/"private"
CANDIDATE = "OPEN_SHARED_COMPACT"
METHODS = (CANDIDATE, *old.ALL)
TRACKS = old.TRACKS
STRATA = ("all_A","B_only","contains_C")


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def fixed_panel():
    prior_freeze,cards,scores = old.read_scores()
    reference = old.read(HISTORICAL/"LEAGUE_RPE.json")
    verify(old.summarize(cards,scores,old.ALL)==reference["all_methods_both_tracks"]
           and reference["freeze"]==prior_freeze, "Original 12-method totals changed")
    roster = {u:c for u,c in cards.items() if all(scores[u][a][t] is not None for a in old.ALL for t in TRACKS)}
    verify(len(roster)==144 and sum(c["positions"] for c in roster.values())==776, "Wrong original intersection")
    return prior_freeze,roster,scores


def checked_grades(plan,done,roster,scores):
    prior = old.private(HISTORICAL.name,"SETTLED")
    verify(old.digest(plan)==done["freeze"]==old.read(HERE/"REGISTRATION.json")["freeze"]
           and plan["parent"]==old.digest(prior), "Different new freeze or parent settlement")
    for name,expected in plan["files"].items():
        verify(sha256((HERE.parent/name).read_bytes()).hexdigest()==expected, "Frozen dependency changed")
    prev = old.index(prior["rows"],roster,("DELIVER",))
    new = old.index(done["rows"],roster,("INCUMBENT","COMPACT"))
    old_closed_freeze = old.private(HISTORICAL.name,"TRIAL_FROZEN")
    verify(plan["service"]==old_closed_freeze["service"], "Service binding changed")
    physical = {}
    for rec in done["ledger"]:
        if rec["unit"]["stage"]=="OpenWriter":
            k = rec["unit"]["root_id"], rec["request_sha256"]
            verify(k not in physical,"Duplicate request within task")
            physical[k] = rec
    observed = {}
    states = {}
    for u,c in roster.items():
        card = plan["cards"][u]
        inc = new[u,"INCUMBENT"]
        row = new[u,"COMPACT"]
        verify(card["incumbent"]==prev[u,"DELIVER"] and inc=={**card["incumbent"],"method":"INCUMBENT"}
               and all(c[k]==card[k] for k in ("group","positions","stratum","score_frames")),
               "New ordinary and old deployed B2 do not have the same delivery, grades or judge frames")
        if not card["active"]:
            verify(row=={**inc,"method":"COMPACT"},"Unchanged branch differs")
            observed[u]="inherited_incumbent"
        else:
            wire = card["wires"]["COMPACT"]
            h = old.digest(wire)
            verify(h==row["actor_request_sha256"] and wire["messages"][1:]==card["wires"]["INCUMBENT"]["messages"][1:],
                   "Active writer request or exposure changed")
            ref = card["refs"].get("COMPACT")
            if not ref and u in plan["selected"]:
                ref = card["refs"].get("PAIR_COMPACT")
            if ref:
                record_path = HERE.parents[2]/ref
                rec = old.read(record_path)
                verify(rec["unit"]["root_id"]==u and rec["reference_config_sha256"]==plan["service"]
                       and old.digest(old.read(record_path.with_name("request.json")))==rec["request_sha256"]==h
                       and rec["status"]==row["actor_status"], "Historical writer reference changed")
                observed[u]="historical_writer"
            elif (u,h) in physical:
                rec=physical[u,h]
                verify(rec["reference_config_sha256"]==plan["service"] and rec["status"]==row["actor_status"],
                       "New writer status differs from its ledger")
                observed[u]="new_writer"
            else:
                verify(row["actor_status"]=="NO_WRITER_ASSIGNED","Missing writer receipt")
                observed[u]="no_writer_assigned"
        if row["actor_status"]=="OK":
            verify(sha256(row["answer"].encode()).hexdigest()==row["answer_sha256"], "Delivered answer digest differs")
        grades={}
        states[u]={}
        for track in TRACKS:
            grade = old.SCORE({"positions":c["positions"],"archive":{track:row.get("scores",{}).get(track)}},"archive",track)
            verify(grade is None or (row["actor_status"]=="OK" and 0<=grade["matched"]<=c["positions"]),
                   "Numerical result without a valid answer")
            grades[track]=grade
            rating=row.get("scores",{}).get(track) or {}
            states[u][track]=row["actor_status"]+"/"+str(rating.get("status","NO_GRADE_FIELD"))
        scores[u][CANDIDATE]=grades
    return observed,states


def summary(uids,cards,scores):
    result = {"tasks":len(uids),"groups":len({cards[u]["group"] for u in uids}),
              "positions":sum(cards[u]["positions"] for u in uids),"tracks":{}}
    for track in TRACKS:
        table={}
        for a in METHODS:
            cells = [scores[u][a][track] for u in uids]
            table[a] = {"match":sum(x["matched"] for x in cells),"exact_tasks":sum(x["exact"] for x in cells)}
        for a,value in table.items():
            value["new_minus_method"] = table[CANDIDATE]["match"]-value["match"]
        result["tracks"][track]=table
    return result


def compare():
    prior_freeze,roster,scores = fixed_panel()
    plan = old.read(PRIVATE/"TRIAL_FROZEN.json")
    done = old.read(PRIVATE/"SETTLED.json")
    origins,states = checked_grades(plan,done,roster,scores)
    paired = [u for u in roster if all(scores[u][CANDIDATE][t] is not None for t in TRACKS)]
    data = {"basis":"Original 144-task 12-method two-track intersection only",
            "old_freeze":prior_freeze,"open_freeze":done["freeze"],"new_requests_for_this_audit":0,
            "assigned_tasks":len(roster),"assigned_positions":sum(c["positions"] for c in roster.values()),
            "assigned_groups":len({c["group"] for c in roster.values()}),
            "assigned_strata":Counter(c["stratum"] for c in roster.values()),
            "endpoint_origins":Counter(origins.values()),"strict":summary(paired,roster,scores),
            "strict_by_origin":{o:summary([u for u in paired if origins[u]==o],roster,scores)
                                for o in sorted(set(origins.values()))},
            "strict_by_stratum":{s:summary([u for u in paired if roster[u]["stratum"]==s],roster,scores) for s in STRATA},
            "coverage":{}}
    for track in TRACKS:
        valid = [u for u in roster if scores[u][CANDIDATE][track] is not None]
        missing = [u for u in roster if u not in valid]
        npos=sum(roster[u]["positions"] for u in valid)
        absent=sum(roster[u]["positions"] for u in missing)
        total=sum(scores[u][CANDIDATE][track]["matched"] for u in valid)
        data["coverage"][track] = {
            "scored_tasks":len(valid),"scored_positions":npos,"missing_tasks":len(missing),"missing_positions":absent,
            "missing_by_stratum":Counter(roster[u]["stratum"] for u in missing),
            "missing_writer_or_score_states":Counter(states[u][track] for u in missing),
            "observed_match":total,"all_assigned_candidate_bounds":[total,total+absent],
            "all_assigned_new_minus_method_bounds":{}}
        for a in old.ALL:
            control=sum(scores[u][a][track]["matched"] for u in roster)
            data["coverage"][track]["all_assigned_new_minus_method_bounds"][a]=[total-control,total+absent-control]
    return data


if __name__=="__main__":
    print(json.dumps(compare(),indent=2,ensure_ascii=False,sort_keys=True))
