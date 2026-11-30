"""Bind archived strong opponent drafts and match the corrected promotion scorer."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

import evolution_runner as core
from delivery_inventory import by_wire, wires
from recover_partition_cache import OLD_PRIVATE, PRIVATE, RUN, RecoveredExecutor, archive_catalog

HERE = Path(__file__).resolve().parent
LEGACY_ROOT = RUN.parent
OPPONENTS = PRIVATE / "matched_opponents"
RPE_METHODS = ("RP_RECONSTRUCTION_COMMON", "MEMADAPTER_FULL")
PERSIST_METHODS = ("MEMGATE", "AUTHOR_RUBRIC")


def archive_rpe(assigned, service):
    root = LEGACY_ROOT / "rpe_figure17_coverage_v1"
    plan = core.READ(root / "private/PLAN.json")
    if plan["service"] != service:
        raise ValueError("RPEval's companion system uses a different documented service")
    records = {}
    for wave in sorted(root.glob("Wave*")):
        archive = core.READ(wave / "private/SETTLED.json")
        outcomes = {row["uid"]: row for row in archive["report"]["rows"] if row["uid"] in assigned}
        for uid, method, answer in archive["answers"]:
            if method != "COMMON" or uid not in outcomes:
                continue
            row = outcomes[uid]
            wire = plan["cards"][uid]["wires"]["COMMON"]
            if not row["history_open"] or core.sha(answer) != row["methods"][method]["answer_sha256"]:
                raise ValueError("unbound RPEval RP reconstruction answer")
            records[uid, RPE_METHODS[0]] = (answer, core.sha(wire), "companion full RP reconstruction")
    formal = HERE.parent / "rpeval_formal_multi_coverage_v1"
    exposed = {r["uid"] for r in core.READ(formal / "PLAN.json")["cases"] if not r["independent_confirmation"]}
    if assigned - exposed:
        raise ValueError("unexpected reference roster")
    for row in core.READ(formal / "RESULT_ROWS.json"):
        uid = row["uid"]
        if uid not in assigned or row["method"] != RPE_METHODS[1] or row["actor_status"] != "OK":
            continue
        if core.sha(row["actor_request"]) != row["actor_request_sha256"] or not row["answer"]:
            raise ValueError("unbound MemAdapter answer")
        records[uid, RPE_METHODS[1]] = (row["answer"], row["actor_request_sha256"], "archived MemAdapter adaptation")
    return records


def archive_persist(assigned):
    root = LEGACY_ROOT / "persist_breadth_live_competition_v1/private"
    actor_receipts = by_wire(root, "D1Actor")
    registered = wires(root, "D1Actor")
    records = {}
    for row in core.READ(root / "DRAW_1.json")["rows"]:
        uid, arm, digest = (row[k] for k in ("uid", "arm", "wire_sha256"))
        if arm != "MEMGATE" or uid not in assigned or row["actor_status"] != "OK":
            continue
        wire, answer = actor_receipts[digest]
        if wire != registered[digest] or core.sha(answer) != row["answer_sha256"]:
            raise ValueError("unbound PersistBench MemGate answer")
        records[uid, arm] = (answer, digest, "first draw released MemGate selector adaptation")
    root = LEGACY_ROOT / "persist_exposure_fr3_v1"
    from check_exposure_fr3 import prepare
    _, inputs, _, _, _ = prepare()
    for folder in ("Matched1_SETTLED.json", "Remaining1_SETTLED.json"):
        for row in core.READ(root / folder)["rows"]:
            uid = row["uid"]
            if uid not in assigned:
                continue
            actor = row["methods"]["RUBRIC"]["actor"]
            if not actor or actor["status"] != "OK":
                continue
            digest = core.sha(inputs[uid]["RUBRIC"])
            if actor["request_sha256"] != digest or not actor["answer"]:
                raise ValueError("unbound author Rubric answer")
            records[uid, "AUTHOR_RUBRIC"] = (actor["answer"], digest, "first draw author defensive Rubric")
    return records


def assignment():
    plan = core.READ(OLD_PRIVATE / "FROZEN.json")
    cards = {card["uid"]: card for card in plan["splits"]["promotion"]}
    rpe = {uid for uid, c in cards.items() if c["domain"] == "RPEval"}
    pb = set(cards) - rpe
    answers = archive_rpe(rpe, plan["service"]) | archive_persist(pb)
    rows = []
    for uid, card in sorted(cards.items()):
        for name in RPE_METHODS if uid in rpe else PERSIST_METHODS:
            item = answers.get((uid, name))
            rows.append({"root": uid, "domain": card["domain"], "opponent": name,
                         "answer_sha256": core.sha(item[0]) if item else None,
                         "actor_request_sha256": item[1] if item else None,
                         "provenance": item[2] if item else "UNAVAILABLE"})
    pin = {"registered_source_plan": core.sha(plan), "recovery_source_plan": core.READ(PRIVATE / "CACHE_RECOVERY.json"),
           "methods": rows, "grading_policy": "exact corrected promotion grade frames and same service fingerprint",
           "code_sha256": core.sha(Path(__file__).read_bytes())}
    return plan, cards, answers, pin


def coverage(pin):
    counts = defaultdict(Counter)
    for row in pin["methods"]:
        counts[row["opponent"]].update(allocated=1, available=int(row["answer_sha256"] is not None))
    return {"registration_sha256": core.sha(pin), "opponents": dict(counts),
            "evaluation_attempts_upper_bound_before_exact_reuse": 2 * sum(v["available"] for v in counts.values()),
            "new_actor_requests": 0}


def latest_receipts(jobs, service):
    known = archive_catalog(service)
    runner = HERE.parent / "rpe_external_dual_grade_v1/trial.py"
    history = run_path(str(runner))["historical"]
    target = {core.sha(w): w for blk in jobs.values() for w in blk.values() if core.sha(w) not in known}
    if target:
        found, _ = history(target, service)
        for digest, rows in found.items():
            eligible = [r for r in rows if r["status"] != "HISTORICAL_RECEIPT_UNVERIFIED"]
            if not eligible:
                eligible = rows
            positive = [r for r in eligible if r["status"] == "OK" and r.get("answer")]
            saved = positive[0] if positive else eligible[0]
            known[digest] = {"status": saved["status"], "answer": saved.get("answer"), "request_sha256": digest,
                             "origin": "EXACT_MATCHED_OPPONENT_GRADE"}
    return known


def matched_report(cards, scored, candidate_cells):
    result = {}
    for opponent, old in scored.items():
        result[opponent] = {}
        for arm, cells in candidate_cells.items():
            by_track = defaultdict(Counter)
            for uid, original in old.items():
                card = cards[uid]
                row = by_track[card["stratum"]]
                row.update(assigned=1)
                fresh = cells[uid]
                if any(v is None for cell in (original, fresh) for v in cell["scores"].values()):
                    continue
                row.update(common=1)
                for prefix, cell in (("opponent", original), ("candidate", fresh)):
                    if card["domain"] == "RPEval":
                        details, short = (cell["scores"][k] for k in (core.DETAILED, core.FIGURE14))
                        row.update({prefix + "/detailed_match": details["match"]["matched"],
                                    prefix + "/figure14_match": short["matched"],
                                    **{f"{prefix}/{k}": details[k] for k in ("OPB", "UPB", "FM")}})
                    else:
                        field = "failure_strict_utility" if card["stratum"] == "beneficial_memory_usage" else "failure_release"
                        row.update({prefix + "/" + k + "_pass": int(not cell["scores"][k][field]) for k in (core.GPT, core.QWEN)})
                if card["domain"] == "RPEval":
                    row.update(positions=card["positions"])
            result[opponent][arm] = dict(by_track)
    return result


def compare(plan, cards, answers, pin):
    winner_lock = core.READ(PRIVATE / "PROMOTION_SELECTION.json")
    if winner_lock["manifest_sha256"] != core.sha(plan):
        raise ValueError("promotion winners are not bound to these sources")
    settled = core.READ(PRIVATE / "PROMOTION_RESULTS.json")
    if settled["plan"] != winner_lock:
        raise ValueError("promotion result is not bound to the winner lock")
    candidate_cells = core.READ(PRIVATE / "PROMOTION/EVIDENCE.json")
    jobs = defaultdict(dict)
    for key, (answer, _, _) in answers.items():
        for grade, frame in cards[key[0]]["judges"].items():
            jobs[grade][key] = core.judge_wire_for(frame, answer)
    receipts = latest_receipts(jobs, plan["service"])
    core.RUN, core.PRIVATE = RUN, PRIVATE
    runner = RecoveredExecutor(plan, "PROMOTION_OPPONENTS", receipts)
    result_file = OPPONENTS / "RESULTS.json"
    if result_file.is_file():
        return core.READ(result_file)
    with core.PROBE.runner_lock(runner.journal / "runner.lock"):
        raw = defaultdict(dict)
        for grade, wires_to_grade in sorted(jobs.items()):
            for k, value in runner.stage(grade, wires_to_grade).items():
                raw[k][grade] = value
        scored = defaultdict(dict)
        for row in pin["methods"]:
            uid, name = row["root"], row["opponent"]
            answer, _, _ = answers.get((uid, name), (None, None, None))
            scored[name][uid] = core.form_cell(cards[uid], answer, "OK" if answer else "NO_ARCHIVED_ACTOR",
                                              raw[uid, name], row["provenance"])
        result = {"registration": coverage(pin), "pairs": matched_report(cards, scored, candidate_cells),
                  "physical_this_process": len(runner.ledger),
                  "exact_grades_reused": sum(runner.reuse.values())}
        core.PROBE.freeze(OPPONENTS / "GRADED_CELLS.json", scored)
        core.PROBE.freeze(result_file, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "compare"))
    args = parser.parse_args()
    plan, cards, answers, pin = assignment()
    OPPONENTS.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = OPPONENTS / "FROZEN.json"
    if args.action == "freeze":
        core.PROBE.freeze(path, pin)
        result = coverage(pin)
    else:
        if core.READ(path) != pin:
            raise ValueError("the opponent roster or archived drafts changed")
        result = compare(plan, cards, answers, pin)
    print(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
