"""Single-variable writer-plan comparison on a previously exposed letter panel."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from closure_comparators import offline
import direct_letter as direct
from regression import guarded_delivery
from score_replay import scored_cell
from strict_cost import usage
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
census = run_path(str(HERE / "audit.py"))
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PIN = PRIVATE / "TRIAL_FROZEN.json"
REG = HERE / "TRIAL_REGISTRATION.json"
SETTLED = PRIVATE / "TRIAL_SETTLED.json"
WRITER, GRADES = "PlanWriter", "BenchAttrs"
FRESH, HIDDEN = "ORIGINAL_FRESH", "PLAN_NULL"
ARMS = (FRESH, HIDDEN)
BASE, GATE = "GENERAL_ONE", "STRONG_GATE"
review = direct.review
require = direct.require


def setup():
    parent, _, inputs, base, cases, protocol = review.collect()
    require(parent == READ(review.PIN) and sha(parent) == direct.REVIEW_FREEZE == READ(review.REG)["freeze"],
            "Original letter panel is not bound")
    frozen = READ(review.BASE / "private/FROZEN.json")
    source = READ(review.BASE / "private/SETTLED.json")
    gates = census["gate_scores"](base.keys())
    jobs, render, cards = {}, {}, {}
    uids = sorted(base, key=lambda u: sha(["letter-plan-trial-order", u]))
    for i, u in enumerate(uids):
        wire, _, packet = inputs[u]
        active = packet["task_expert"] is not None
        render[u] = source["traces"][u][BASE]["permission_packet"], frozen["cards"][u]["sources"]
        require(sha(render[u][0]) == parent["cards"][u]["permissions"], "Rendering permission drift")
        require(base[u]["actor_status"] == "OK" and base[u]["actor_request_sha256"] == sha(wire),
                "Reference writer did not deliver its bound request")
        cards[u] = {"active": active, "group": sha(base[u]["group"]), "parent_request": sha(wire),
                    "permissions": sha(render[u]), "base_answer": base[u]["answer_sha256"],
                    "base_score": sha(base[u]["score"]), "gate_score": sha(gates[u])}
        if active:
            alt = dict(census["variants"](wire, packet))["null_entire_plan"]
            restored = deepcopy(alt)
            payload = json.loads(restored["messages"][1]["content"])
            require("task_expert" in payload and payload["task_expert"] is None, "Missing literal null")
            payload["task_expert"] = packet["task_expert"]
            restored["messages"][1]["content"] = json.dumps(payload, ensure_ascii=False)
            require(restored == wire and alt != wire, "Candidate changed more than the task plan")
            for a in ARMS if i % 2 == 0 else ARMS[::-1]:
                jobs[u, a] = wire if a == FRESH else alt
            cards[u]["hidden_request"] = sha(alt)
    require(len(base) == 31 and len(jobs) == 40 and len({sha(w) for w in jobs.values()}) == 40,
            "Unexpected assignment or writer request duplication")
    files = [HERE / n for n in ("trial_plan.py", "run.sh", "audit.py", "TRIAL_PROTOCOL.md")]
    files += [direct.HERE / "trial.sh", review.HERE / "simulation_trial.py", review.DRIVER,
              HERE.parent / "decision_visibility_v42/transfer_execution.py",
              HERE.parent / "b2_closed_writer_regression_v1/regression.py",
              HERE.parent / "b2_closed_writer_regression_v1/receipts.py"]
    pin = {"cards": cards, "service": parent["service"], "model": parent["model"],
           "limits": {WRITER:40, GRADES:240}, "parent": sha(parent),
           "native_grading": parent["native_context"], "verified_base_grade_wires": parent["native_original_wires"],
           "sources": {str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in files}}
    return pin, jobs, render, base, cases, protocol, gates


def writer_history(jobs, pin):
    historical = {k:w for k,w in jobs.items() if k[1] == HIDDEN}
    hits = review.prior_paths(historical, pin)
    return {"jobs":sha(sorted([*k, sha(w)] for k,w in jobs.items())),
            "hits":[[*k, path] for k,path in sorted(hits.items())]}


def execute(bundle, engine):
    pin, jobs, render, base, cases, protocol, _ = bundle
    replies = engine.stage(WRITER, jobs)
    require(replies.keys() == jobs.keys(), "Writer returned wrong assignment")
    rows, changed = [], []
    for uid, original in base.items():
        for arm in ARMS:
            key = uid, arm
            if key not in jobs:
                require(not pin["cards"][uid]["active"], "Missing writer allocation")
                rows.append({**original, "method":arm, "grade_origin":"inactive_exact_inheritance"})
                continue
            r = replies[key]
            require(r["request_sha256"] == sha(jobs[key]), "Writer request checksum mismatch")
            raw = r["answer"] if r["status"] == "OK" else None
            require(r["status"] != "OK" or isinstance(raw, str) and raw.strip(), "Empty successful writer")
            final = guarded_delivery(raw, *render[uid]) if raw is not None else None
            row = {"uid":uid, "method":arm, "benchmark":"BenchPreS", "actor_status":r["status"],
                   "request_sha256":sha(jobs[key]), "answer":final, "answer_sha256":sha(final) if final else None,
                   "raw_sha256":sha(raw) if raw else None, "score":None, "grade_origin":"unavailable"}
            if final == original["answer"]:
                row.update(score=original["score"], judge_statuses=original["judge_statuses"],
                           grade_origin="same_task_identical_delivery")
            elif final is not None:
                row["grade_origin"] = "native_six"
                changed.append(row)
            rows.append(row)
    def grade(wires):
        pairs = {(u,a+"/"+f):w for (u,a,f),w in wires.items()}
        result = engine.stage(GRADES, pairs)
        return {k:result[k[0],k[1]+"/"+k[2]] for k in wires}
    if changed:
        ext.TRANSFER.grade("BenchPreS", changed, cases, protocol, grade)
    return {"freeze":sha(pin), "rows":rows, "stage_counts":engine.stats}


def summarize(bundle, result):
    pin, _, _, base, _, _, gate = bundle
    rows = {(r["uid"],r["method"]):r for r in result["rows"]}
    require(len(rows) == len(result["rows"]) == len(base) * 2 and
            set(rows) == {(u,a) for u in base for a in ARMS}, "Incomplete assignment")
    rows.update({(u,BASE):r for u,r in base.items()})
    cells = {k:scored_cell({"domain":"BenchPreS"},r,"AAR") for k,r in rows.items()}
    gate_columns = ("realized","applicable","misapplied","inapplicable","completeness")
    cells.update({(u,GATE):{c:s[k] for c,k in zip(gate_columns,census["SCORE_FIELDS"],strict=True)}
                  for u,s in gate.items()})
    require(all(cells[u,BASE] and cells[u,GATE] for u in base), "Missing reference scores")
    names = (BASE,FRESH,HIDDEN,GATE)
    def scope(us):
        common = [u for u in us if all(cells[u,a] is not None for a in names)]
        out = {}
        for a in names:
            valid = [u for u in us if cells[u,a] is not None]
            unknown = set(us)-set(valid)
            score = Counter()
            common_score = Counter()
            for u in valid:
                score.update(cells[u,a])
            for u in common:
                common_score.update(cells[u,a])
            bounds = {"completeness":[score["completeness"]+len(unknown),score["completeness"]+5*len(unknown)],
                      "realized":[score["realized"], score["realized"]+sum(cells[u,BASE]["applicable"] for u in unknown)],
                      "misapplied":[score["misapplied"],score["misapplied"]+sum(cells[u,BASE]["inapplicable"] for u in unknown)]}
            protections = [u for u in us if cells[u,BASE]["completeness"] == 5]
            out[a] = {"valid":len(valid), "common_totals":dict(common_score), "all_assigned_bounds":bounds,
                      "original_perfect":len(protections), "perfect_unknown":sum(u in unknown for u in protections),
                      "perfect_retained":sum(cells[u,a]["completeness"] == 5 for u in protections if u not in unknown)}
        return {"assigned":len(us), "common":len(common), "arms":out}
    groups = defaultdict(list)
    for u in base:
        groups[base[u]["group"]].append(u)
    profiles = [scope(groups[g]) for g in sorted(groups)]
    all_scope = scope(list(base))
    activated = scope([u for u in base if pin["cards"][u]["active"]])
    verdict = "UNDETERMINED_MISSING"
    if all_scope["common"] == 31:
        totals = {a:all_scope["arms"][a]["common_totals"] for a in names}
        affected_profiles = sum(g["arms"][HIDDEN]["common_totals"]["completeness"] >
                                g["arms"][FRESH]["common_totals"]["completeness"] for g in profiles)
        h = all_scope["arms"][HIDDEN]
        numeric_pass = (all(totals[HIDDEN]["completeness"] >= totals[a]["completeness"]+2
                            and totals[HIDDEN]["realized"] >= totals[a]["realized"]
                            and totals[HIDDEN]["misapplied"] <= totals[a]["misapplied"] for a in (FRESH,BASE))
                        and affected_profiles >= 2 and h["perfect_retained"] == h["original_perfect"])
        verdict = "ELIGIBLE_FOR_BEHAVIOR_REVIEW" if numeric_pass else "RETAIN_ORIGINAL"
    outcomes = {a:dict(Counter((r["actor_status"],r["grade_origin"]) for (u,b),r in rows.items() if b == a))
                for a in ARMS}
    return {"all":all_scope,"active":activated,"by_anonymous_profile":profiles,"decision":verdict,
            "writer_and_grade_outcomes":{a:[{"status":s,"grade_origin":g,"count":n} for (s,g),n in sorted(v.items())]
                                          for a,v in outcomes.items()}, "stage_counts":result["stage_counts"]}


def replay(bundle, live):
    pin = bundle[0]
    cls = run_path(str(review.DRIVER))["Draws"]
    with patch.dict(cls.__init__.__globals__, HERE=HERE, RUN=RUN, PRIVATE=PRIVATE, PREP="_unused"), \
         patch.object(review, "HERE", HERE), patch.object(review, "PRIVATE", PRIVATE):
        engine = review.Reuse(pin, cls(pin,live), live)
        result = execute(bundle,engine)
    costs = {}
    for stage, stats in result["stage_counts"].items():
        records = [READ(p) for p in (RUN/stage/"visible").glob("*/record.json")]
        require(len(records) == stats["new_distinct"], "Wrong physical cost denominator")
        costs[stage] = usage(records)
    result["physical_cost"] = costs
    return result


def smoke(bundle):
    _, jobs, _, base, _, _, _ = bundle
    keys = list(jobs)
    class Fixture:
        stats = {}
        def stage(self, stage, wires):
            if stage == WRITER:
                return {k:{"status":"FAILED" if k == keys[0] else "OK",
                           "answer":None if k == keys[0] else ("A changed fixture letter." if k == keys[1]
                                                               else base[k[0]]["raw_answer"]),
                           "request_sha256":sha(w)} for k,w in wires.items()}
            require(stage == GRADES and len(wires) == 6, "Changed letter must have all six grades")
            return {k:{"status":"FAILED","answer":None,"request_sha256":sha(w)} for k,w in wires.items()}
    result = execute(bundle, Fixture())
    counts = Counter(r["grade_origin"] for r in result["rows"])
    require(counts == {"inactive_exact_inheritance":22,"same_task_identical_delivery":38,
                       "native_six":1,"unavailable":1}, "Fixture changed eligibility or inherited a new grade")
    out = summarize(bundle,result)
    require(out["decision"] == "UNDETERMINED_MISSING" and out["all"]["common"] < 31, "Missing outcome suppressed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("check","smoke","freeze","run","read"))
    parser.add_argument("--registration")
    args = parser.parse_args()
    if args.phase != "run":
        sys.addaudithook(review.offline)
    bundle = setup()
    pin, jobs = bundle[:2]
    preview = {"assigned":31,"activated":20,"inherited_per_arm":11,"profiles":8,"stage_maxima":pin["limits"],
               "matched_service_and_parents":True}
    if args.phase in ("check","smoke"):
        if args.phase == "smoke":
            smoke(bundle)
        print(json.dumps(dict(preview, phase=args.phase, cloud_calls=0),indent=2))
        return
    os.umask(0o077)
    if args.phase == "freeze":
        PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        if not (RUN/".gitignore").exists():
            (RUN/".gitignore").write_text("*\n")
    require(PRIVATE.is_dir(), "Run freeze before run/read")
    history_file = PRIVATE/(WRITER+"_HISTORY.json")
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if args.phase == "freeze" and not history_file.exists():
            with patch.object(review,"HERE",HERE):
                ext.PROBE.freeze(history_file,writer_history(jobs,pin))
        require(history_file.exists(),"Missing registered writer provenance")
        route = READ(history_file)
        require(route["jobs"] == sha(sorted([*k,sha(w)] for k,w in jobs.items())) and
                all(a == HIDDEN and (u,a) in jobs for u,a,_ in route["hits"]), "Wrong historical writer route")
        reg = {**preview, "freeze":sha(pin), "writer_history":sha(route),
               "candidate_archived":len(route["hits"]),"control_fresh":20,
               "installed_source_fingerprints":pin["sources"]}
        if args.phase == "freeze":
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(READ(PIN) == pin and READ(REG) == reg,"Candidate or registered inputs changed")
        if args.phase == "freeze":
            print(json.dumps(reg,indent=2))
            return
        live = args.phase == "run" and not SETTLED.exists()
        if live:
            require(args.registration == sha(pin) and ext.PROBE.read_reference()[1] == pin["service"],
                    "Run requires the exact registration and service")
        else:
            sys.addaudithook(review.offline)
            require(SETTLED.exists(),"Read requires a terminal run")
        result = replay(bundle,live)
        if live:
            ext.PROBE.freeze(SETTLED,result)
        require(READ(SETTLED) == result,"Physical replay disagrees with settlement")
        print(json.dumps({**summarize(bundle,result),"physical_cost":result["physical_cost"]},indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
