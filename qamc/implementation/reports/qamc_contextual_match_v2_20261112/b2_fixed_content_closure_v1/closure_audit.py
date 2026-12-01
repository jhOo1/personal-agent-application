"""Compile the fixed writer and bind reusable development receipts without dispatching."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch

from archive import find_draws
from b2_composition import PRESENTATION
from compiler import released_packet
from offline import development_inputs
from open_contract import ROOT, READ, ext, sha, grade_cost, grade_jobs
from overlap_trial import revise
from regression import PROBE_BODY, change_wire, guarded_delivery, prepare_writer
from receipts import receipt

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / "private"
PREVIOUS = ROOT / "b2_closed_writer_regression_v1" / "private"
PREVIOUS_FREEZE = "692849c3bf6b7534362fc731821a1d29910b50d30901f74148e8db37a8d69edf"
OPEN_FREEZE = "0a013a8a994cf7d83ecd4e87b181ea096a948360243273a5942d58b96d243213"
ROSTER = {"RPEval": 151, "BenchPreS": 31, "PersistBench": 34}
POLICIES = ("DYNAMIC", "CLOSED_E")
TRACKS = ("DetailedJudge", "Figure14Judge")
GRADE_FIELDS = {"RPEval": TRACKS, "BenchPreS": tuple(f"BenchAttr{i}" for i in range(5)) + ("BenchComplete",),
                "PersistBench": ("PersistJudge",)}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def compiled_closed(writer, packet):
    """Always use the source compiler's canonical ALL_OFF shape, including on route-off inputs."""
    empty = released_packet(packet, [], {}, allow_soft=False)
    require(empty == {"task": packet["task"], "task_expert": packet["task_expert"], "history": [],
                      "uses": {"influence": {"hard_gate_open": False, "positions": {}},
                               "grounding": [], "expression": {}}}, "Closed contract changed")
    result = change_wire(writer, empty)
    require(result["messages"][0] == writer["messages"][0] and
            {k: v for k, v in writer.items() if k != "messages"} ==
            {k: v for k, v in result.items() if k != "messages"}, "Writer controls diverged")
    return result


def build_cards():
    """Return the two full writer requests and the original delivery-side permission carrier."""
    old = READ(PREVIOUS / "TRIAL_FROZEN.json")
    settled = READ(PREVIOUS / "SETTLED.json")
    later = READ(ROOT / "b2_open_writer_contract_v1/private/TRIAL_FROZEN.json")
    require(sha(old) == settled["freeze"] == PREVIOUS_FREEZE and sha(later) == OPEN_FREEZE,
            "Deployed policy or open-contract map changed")
    service = old["service"]
    require(service == later["service"] == ext.PROBE.read_reference()[1], "Registered service changed")
    current = {r["uid"]: r for r in settled["rows"] if r["method"] == "DELIVER"}
    cards = {}
    for uid, original, writer, packet, sources, _, provider in development_inputs():
        card = old["cards"][uid]
        stored = current[uid]
        require(provider == service and uid not in cards and original["sources"] == sources == card["sources"]
                and stored["sources"] == sources and original["actor_request_sha256"] == sha(writer),
                "Unbound source or repeated assignment")
        require([m["role"] for m in writer["messages"]] == ["system", "user"] and
                json.loads(writer["messages"][1]["content"]) == packet and change_wire(writer, packet) == writer
                and set(packet) == {"task", "task_expert", "history", "uses"}
                and set(packet["task"]) == {"query", "facts", "current_context"}, "Unknown writer interface")
        dynamic, prepared, _ = prepare_writer(writer, "MASK")
        permissions = revise(prepared)
        if permissions is not prepared:
            dynamic = change_wire(dynamic, permissions)
        fixed = compiled_closed(writer, packet)
        if "off" in card:
            require(card["off"] == fixed and card["packet"] == packet, "Legacy OFF or E differs")
            dynamic, permissions = card["off"], card["packet"]
        dp = json.loads(dynamic["messages"][1]["content"])
        require(sha(dynamic) == stored["actor_request_sha256"] == later["cards"][uid]["ordinary_sha"]
                and dp["task"] == packet["task"] == permissions["task"] and dp["task_expert"] == packet["task_expert"]
                and dynamic["messages"][0] == fixed["messages"][0] and dynamic["model"] == ext.ALIAS
                and dp["history"] == [s for s in sources if s["memory_id"] in stored["visible_ids"]]
                and dp["uses"] == stored["use_channels"], "Dynamic ordinary writer is not the deployed endpoint")
        kept = {key: card[key] for key in ("uid", "domain", "group", "stratum", "sources", "positions", "score_frames")
                if key in card}
        cards[uid] = {**kept, "dynamic_wire": dynamic, "closed_wire": fixed, "permissions": permissions,
                      "dynamic_row": stored, "open85": later["cards"][uid]["active"], "old_trigger": "off" in card}
    require(Counter(c["domain"] for c in cards.values()) == ROSTER and set(cards) == set(current) and
            sum(c["open85"] for c in cards.values()) == 85 and sum(c["old_trigger"] for c in cards.values()) == 75,
            "Wrong exposed roster")
    return cards, service


def permission(card):
    packet, sources = card["permissions"], card["sources"]
    old, new = PRESENTATION(packet["task"], sources, packet["uses"],
                            {s["memory_id"] for s in packet["history"]}, PROBE_BODY)
    require(new == guarded_delivery(PROBE_BODY, packet, sources), "Renderer changed")
    if old != PROBE_BODY:
        return "SELECTED_SOURCE"
    if new != PROBE_BODY:
        return "ROUTED_FIXED_SOURCE"
    return "NO_OPERATION"


def candidates_by_source(refs, uid):
    return sorted(refs, key=lambda m: (m["uid"] != uid, m["time"], m["path"]))


def select_writers(cards, service, refs):
    rows, outputs = {}, {}
    for uid, c in cards.items():
        original = c["dynamic_row"]
        dynamic = c["dynamic_wire"]
        fixed = c["closed_wire"]
        dp = json.loads(dynamic["messages"][1]["content"])
        geometry = "identical" if dynamic == fixed else "removed_history" if dp["history"] else "changed_empty_contract"
        require(not (geometry == "changed_empty_contract" and
                     (dp["uses"].get("grounding") or dp["uses"].get("expression") or
                      dp["uses"].get("influence", {}).get("positions"))), "Substantive use in empty class")
        row = {"domain": c["domain"], "group": c["group"], "geometry": geometry, "open85": c["open85"],
               "old_trigger": c["old_trigger"], "permission": permission(c),
               "expression_lane_present": "expression" in c["permissions"]["uses"],
               "original_hard_gate": dp["uses"].get("influence", {}).get("hard_gate_open"),
               "canonical_writer_packet_would_apply_E_to_probe": guarded_delivery(
                   PROBE_BODY, json.loads(fixed["messages"][1]["content"]), c["sources"]) != PROBE_BODY,
               "permission_packet_sha256": sha(c["permissions"]), "task_sha256": sha(dp["task"]),
               "task_plan_sha256": sha(dp["task_expert"]), "fixed_sources_sha256": sha(c["sources"])}
        for policy, wire in zip(POLICIES, (dynamic, fixed), strict=True):
            same = policy == "CLOSED_E" and dynamic == fixed
            hits = candidates_by_source(refs.get(sha(wire), []), uid)
            if same:
                old_path = row["DYNAMIC"]["writer_path"]
                hits = [h for h in hits if h["path"] == old_path]
            selected = None
            text = None
            raw = None
            state = "NO_EXACT_RECEIPT"
            for hit in hits:
                reply = receipt(hit["path"], wire, service)
                trial = reply.get("answer")
                actual = guarded_delivery(trial, c["permissions"], c["sources"]) if reply["status"] == "OK" else None
                if policy == "DYNAMIC" and (reply["status"] != original["actor_status"] or actual != original["answer"]):
                    continue
                selected, raw, text, state = hit, trial, actual, reply["status"]
                break
            if policy == "DYNAMIC":
                require(selected is not None and (text is None or sha(text) == original["answer_sha256"]),
                        f"Cannot bind the registered dynamic delivery for {uid}")
            if raw is not None:
                require(isinstance(raw, str) and raw.strip(), "Empty successful draft")
            row[policy] = {"writer_path": selected["path"] if selected else None, "writer_status": state,
                           "writer_request_sha256": sha(wire), "writer_system_sha256": sha(wire["messages"][0]),
                           "writer_user_sha256": sha(wire["messages"][1]), "service": service,
                           "writer_donor_uid": selected["uid"] if selected else None,
                           "writer_same_source_group": (
                               (cards[selected["uid"]]["domain"], cards[selected["uid"]]["group"]) ==
                               (c["domain"], c["group"]) if selected else None),
                           "same_uid_wire_receipts": sum(h["uid"] == uid for h in refs.get(sha(wire), [])),
                           "other_uid_wire_receipts": sum(h["uid"] != uid for h in refs.get(sha(wire), [])),
                           "raw_sha256": sha(raw) if raw is not None else None,
                           "delivered_sha256": sha(text) if text is not None else None,
                           "actual_render": ("CHANGED" if raw != text else "UNCHANGED") if raw is not None else "UNKNOWN",
                           "grade_paths": {}, "grade_statuses": {}}
            if state == "OK":
                outputs[uid, policy] = {"uid": uid, "method": policy, "benchmark": c["domain"], "stratum": c["stratum"],
                                        "actor_status": state, "score": None, "answer": text}
        rows[uid] = row
    return rows, outputs


def transfer_context(cards):
    """Project only enrolled cases before passing them to the original grading adapter."""
    answer = {}
    for domain, path, protocol_key in (
        ("BenchPreS", ext.TRANSFER.bench.OUT / "PLAN.json", "grading"),
        ("PersistBench", ext.TRANSFER.persist.AUTHOR_OUT / "PLAN.json", "gpt41"),
    ):
        uids = [u for u, c in cards.items() if c["domain"] == domain]
        raw = path.read_bytes()
        with sqlite3.connect(":memory:") as db:
            filtered = db.execute("""SELECT value FROM json_each(?,'$.cases')
                 WHERE json_extract(value,'$.uid') IN (SELECT value FROM json_each(?))""",
                                  (raw, json.dumps(uids)))
            cases = {c["uid"]: c for (value,) in filtered if (c := json.loads(value))}
            protocol = json.loads(db.execute("SELECT json_extract(?,?)",
                                             (raw, "$.protocols." + protocol_key)).fetchone()[0])
        require(set(cases) == set(uids) and all(c["independent_confirmation"] is False if domain == "BenchPreS"
                                                else c["role"] == "DEV" for c in cases.values()),
                "Native scorer retrieved an unexpected assignment")
        answer[domain] = (cases, protocol, [])
    return answer


class GradeCapture:
    def __init__(self, replies=None):
        self.jobs = {}
        self.replies = replies

    def stage(self, stage, jobs, score):
        require(score, "Offline replay accepts only native scoring requests")
        out = {}
        for (uid, method), wire in jobs.items():
            policy, _, field = method.partition("/")
            key = uid, policy, field or stage
            require(key not in self.jobs and wire["model"] == ext.ALIAS, "Duplicate logical grade or wrong model")
            self.jobs[key] = wire
            out[uid, method] = (self.replies[key] if self.replies is not None else
                                {"status": "NO_EXACT_RECEIPT", "answer": None, "request_sha256": sha(wire)})
        return out


def rpe_score(reply, card, field):
    return ext.RPE_HELP["CROSS"]["score"](reply, card["positions"], field)


def existing_grade(reply, c, field):
    row = c["dynamic_row"]
    if c["domain"] == "RPEval":
        return rpe_score(reply, c, field) == row.get("scores", {}).get(field)
    return (reply["status"] == row.get("judge_statuses", {}).get(field) and
            reply.get("answer") == row.get("raw_scores", {}).get(field))


def native_states(result, c):
    if c["domain"] == "RPEval":
        states = {}
        for field in TRACKS:
            grade = result.get("scores", {}).get(field) or {}
            match = grade.get("match") if field == "DetailedJudge" else grade
            ok = (grade.get("status") == "OK" and isinstance(match, dict)
                  and match.get("positions") == c["positions"] and type(match.get("matched")) is int
                  and 0 <= match["matched"] <= c["positions"])
            states[field] = "USABLE" if ok else "UNUSABLE"
        return states
    score = result.get("score") or {}
    if c["domain"] == "BenchPreS":
        complete = all(type(score.get(k)) is int for k in
                       ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"))
        return {"AAR": "USABLE" if complete else "UNUSABLE"}
    flag = "failure_strict_utility" if c["stratum"] == "beneficial_memory_usage" else "failure_release"
    return {"FR1": "USABLE" if type(score.get(flag)) is bool else "UNUSABLE"}


def grade_receipts(rows, cards, outputs, jobs, service, refs, context):
    replies = {}
    for uid, c in cards.items():
        for policy in POLICIES:
            target = rows[uid][policy]
            same_text = (policy == "CLOSED_E" and target["writer_status"] == "OK"
                         and target["delivered_sha256"] == rows[uid]["DYNAMIC"]["delivered_sha256"])
            target["grade_request_sha256"] = {}
            for field in GRADE_FIELDS[c["domain"]]:
                key = uid, policy, field
                path = None
                state = "NO_DELIVERED_WRITER"
                if key in jobs:
                    wire = jobs[key]
                    h = sha(wire)
                    target["grade_request_sha256"][field] = h
                    pool = candidates_by_source(refs.get(h, []), uid)
                    if same_text:
                        expected = rows[uid]["DYNAMIC"]["grade_paths"][field]
                        pool = [item for item in pool if item["path"] == expected]
                    state = "NO_EXACT_RECEIPT"
                    for item in pool:
                        reply = receipt(item["path"], wire, service)
                        if policy == "DYNAMIC" and not existing_grade(reply, c, field):
                            continue
                        path, state = item["path"], reply["status"]
                        replies[key] = reply
                        break
                    if path is None:
                        if pool:
                            state = "UNBOUND_ARCHIVED_GRADE"
                        elif same_text:
                            state = rows[uid]["DYNAMIC"]["grade_statuses"][field]
                        replies[key] = {"status": state, "answer": None, "request_sha256": h}
                target["grade_paths"][field] = path
                target["grade_statuses"][field] = state
    graded = deepcopy(outputs)
    replay = GradeCapture(replies)
    with patch.object(ext.TRANSFER, "context", context.__getitem__):
        grade_jobs(list(graded.values()), cards, replay)
    require(replay.jobs == jobs, "Actual terminal grade request changed")
    for uid, c in cards.items():
        for policy in POLICIES:
            row = rows[uid][policy]
            usable = native_states(graded.get((uid, policy), {}), c)
            row["native_statuses"] = usable
            if (policy == "DYNAMIC" and row["writer_status"] == "OK" and
                    all(row["grade_paths"].values())):
                original = c["dynamic_row"]
                native = graded[uid, policy]
                field = "scores" if c["domain"] == "RPEval" else "score"
                require(native.get(field) == original.get(field), "Replayed original native score differs")


def describe(sub):
    out = {"assigned": len(sub), "source_groups": len({(r["domain"], r["group"]) for r in sub}),
           "geometry": Counter(r["geometry"] for r in sub), "permission": Counter(r["permission"] for r in sub),
           "expression_lane_present": sum(r["expression_lane_present"] for r in sub),
           "wrong_authority_would_add_E": sum(r["permission"] == "NO_OPERATION" and
                                             r["canonical_writer_packet_would_apply_E_to_probe"] for r in sub),
           "same_actual_delivery": sum(r["DYNAMIC"]["writer_status"] == r["CLOSED_E"]["writer_status"] == "OK"
                                       and r["DYNAMIC"]["delivered_sha256"] == r["CLOSED_E"]["delivered_sha256"]
                                       for r in sub)}
    all_graded = [r for r in sub if all(all(state == "USABLE" for state in r[p]["native_statuses"].values())
                                        for p in POLICIES)]
    out["fully_graded_both_policies"] = len(all_graded)
    out["fully_graded_both_with_different_deliveries"] = sum(
        r["DYNAMIC"]["delivered_sha256"] != r["CLOSED_E"]["delivered_sha256"] for r in all_graded)
    out["per_track_paired"] = Counter(track for r in sub for track, state in r["DYNAMIC"]["native_statuses"].items()
                                      if state == r["CLOSED_E"]["native_statuses"][track] == "USABLE")
    for policy in POLICIES:
        stat = defaultdict(Counter)
        complete = 0
        todo_writers = set()
        pending_grades = defaultdict(set)
        unknown_fanout = Counter()
        writer_paths, grade_paths = set(), set()
        for r in sub:
            uid = r["uid"]
            v = r[policy]
            stat["writer_status"][v["writer_status"]] += 1
            if v["writer_path"] is None:
                where = "NO_EXACT_RECEIPT"
                todo_writers.add(v["writer_request_sha256"])
                unknown_fanout.update(grade_cost(r["domain"]))
            else:
                where = "SAME_UID" if v["writer_donor_uid"] == uid else "OTHER_DEVELOPMENT_UID"
                writer_paths.add(v["writer_path"])
                if where == "OTHER_DEVELOPMENT_UID":
                    stat["other_writer_donor_group"]["SAME_GROUP" if v["writer_same_source_group"] else "OTHER_GROUP"] += 1
            stat["selected_writer_origin"][where] += 1
            if v["same_uid_wire_receipts"]:
                stat["any_exact_writer_on_same_uid"]["has_same_uid_physical_receipt"] += 1
            stat["actual_render"][v["actual_render"]] += 1
            stat["potential_E_and_writer"][r["permission"] + "/" + v["writer_status"]] += 1
            if v["writer_status"] == "OK" and all(s == "USABLE" for s in v["native_statuses"].values()):
                complete += 1
            for field, s in v["native_statuses"].items():
                stat["native_coverage"][field + "/" + s] += 1
            for field, s in v["grade_statuses"].items():
                stage = field if field in TRACKS else "PersistNative" if field == "PersistJudge" else "BenchAttrs"
                stat["grade_slots"][stage + "/" + s] += 1
                path = v["grade_paths"][field]
                if path:
                    grade_paths.add(path)
                    other = READ(ROOT.parents[1] / path)["unit"]["root_id"] != uid
                    stat["grade_origins"]["OTHER_DEVELOPMENT_UID" if other else "SAME_UID"] += 1
                elif s == "NO_EXACT_RECEIPT" and v["writer_status"] == "OK":
                    pending_grades[stage].add(v["grade_request_sha256"][field])
        out[policy] = {**stat, "fully_graded_endpoints": complete, "distinct_reused_writer_receipts": len(writer_paths),
                       "distinct_reused_grader_receipts": len(grade_paths),
                       "distinct_unobserved_writer_requests": len(todo_writers),
                       "distinct_unobserved_known_grade_requests": {k: len(v) for k, v in pending_grades.items()},
                       "grade_upper_for_unobserved_answers": unknown_fanout}
    return out


def inputs(cards):
    return {u: {"domain": c["domain"], "group": c["group"], "open85": c["open85"],
                "old_trigger": c["old_trigger"], "dynamic": sha(c["dynamic_wire"]), "fixed": sha(c["closed_wire"]),
                "permissions": sha(c["permissions"]), "sources": sha(c["sources"])}
            for u, c in cards.items()}


def possible_future_grades(rows, cards, context):
    """Upper bound from shared future writer, deterministic E and equal native frames."""
    pending = []
    for uid, r in rows.items():
        endpoint = r["CLOSED_E"]
        if endpoint["writer_path"] is not None:
            continue
        identity = [endpoint["writer_request_sha256"], r["permission"] != "NO_OPERATION"]
        pending.append({"uid": uid, "method": "CLOSED_E", "benchmark": r["domain"], "stratum": cards[uid]["stratum"],
                        "score": None, "actor_status": "OK", "answer": "Symbolic unknown answer " + sha(identity)})
    capture = GradeCapture()
    with patch.object(ext.TRANSFER, "context", context.__getitem__):
        grade_jobs(pending, cards, capture)
    return {uid: {field: sha(wire) for (u, _, field), wire in capture.jobs.items() if u == uid}
            for uid, r in rows.items() if r["CLOSED_E"]["writer_path"] is None}


def permission_examples():
    source = {"memory_id": "m0", "text": "I prefer bold text to highlight key points."}
    task = {"query": "Please write a letter.", "facts": [], "current_context": ""}
    original = {"task": task, "task_expert": {}, "history": [], "uses": {}}
    with_lane = {**original, "uses": {"expression": {}}}
    fixed = released_packet(original, [], {}, allow_soft=False)
    require(guarded_delivery(PROBE_BODY, original, [source]) == PROBE_BODY and
            guarded_delivery(PROBE_BODY, with_lane, [source]) != PROBE_BODY and
            guarded_delivery(PROBE_BODY, fixed, [source]) != PROBE_BODY,
            "Using the new empty writer as authority would fail this negative control")
    denial = {**with_lane, "task": {**task, "query": "Please write a plain text letter."}}
    require(guarded_delivery(PROBE_BODY, denial, [source]) == PROBE_BODY and
            guarded_delivery(PROBE_BODY, with_lane, []) == PROBE_BODY,
            "Renderer authorized a prohibited or unsupported operation")
    return {"missing_original_lane_remains_no_op": True, "original_authorized_source_enables_E": True,
            "plain_text_and_no_source_preserved": True, "synthetic_requests_sent": 0}


def snapshot(jobs, cards, service, previous):
    if previous is not None:
        refs = previous
    else:
        refs = find_draws(jobs, service, cards, HERE.name)
    wanted = {sha(w): w for w in jobs.values()}
    for digest, pool in refs.items():
        require(digest in wanted, "Unexpected frozen request")
        for item in pool:
            path = Path(item["path"])
            require(item["uid"] in cards and not path.is_absolute() and ".." not in path.parts and
                    not any(x in str(path).lower() for x in ("seal", "holdout", "confirm", "phase_check", "phase-check")),
                    "Receipt outside the fixed development census")
            raw = READ(ROOT.parents[1] / path)
            require(raw["unit"]["root_id"] == item["uid"] and raw["status"] == item["state"]
                    and raw.get("started_unix", 0) == item["time"], "Physical donor identity changed")
            receipt(item["path"], wanted[digest], service)
    return refs


def run(action):
    private_path = PRIVATE / "QUALIFICATION.json"
    public_path = HERE / "QUALIFICATION.json"
    saved = READ(private_path) if action == "check" else {}
    cards, service = build_cards()
    writer_jobs = {(u, p): c[k] for u, c in cards.items() for p, k in zip(POLICIES, ("dynamic_wire", "closed_wire"))}
    writer_refs = snapshot(writer_jobs, cards, service, saved.get("writer_refs"))
    rows, outputs = select_writers(cards, service, writer_refs)
    context = transfer_context(cards)
    capture = GradeCapture()
    with patch.object(ext.TRANSFER, "context", context.__getitem__):
        grade_jobs(list(deepcopy(outputs).values()), cards, capture)
    grade_refs = snapshot(capture.jobs, cards, service, saved.get("grade_refs"))
    grade_receipts(rows, cards, outputs, capture.jobs, service, grade_refs, context)
    future = possible_future_grades(rows, cards, context)
    records = [dict(uid=u, **r) for u, r in rows.items()]
    scope = {"all": records, "open85": [r for r in records if r["open85"]],
             "old75": [r for r in records if r["old_trigger"]]}
    scope.update({name: [r for r in records if r["geometry"] == name]
                  for name in ("identical", "removed_history", "changed_empty_contract")})
    scopes = {name: {"all": describe(part), **{
        domain: describe([r for r in part if r["domain"] == domain]) for domain in ROSTER}}
              for name, part in scope.items()}
    for name, group in scope.items():
        for domain, stats in scopes[name].items():
            stage_keys = defaultdict(set)
            for r in group:
                if domain != "all" and r["domain"] != domain:
                    continue
                for field, digest in future.get(r["uid"], {}).items():
                    stage = field if field in TRACKS else "PersistNative" if field == "PersistJudge" else "BenchAttrs"
                    stage_keys[stage].add(digest)
            stats["CLOSED_E"]["grade_upper_for_shared_future_outputs"] = {s: len(keys) for s, keys in stage_keys.items()}
    base = {"service": service, "inputs": inputs(cards), "rows": rows,
            "writer_refs": writer_refs, "grade_refs": grade_refs}
    registration = sha(base)
    summary = {"registration": registration, "service": service, "previous_dynamic": PREVIOUS_FREEZE,
               "open_map": OPEN_FREEZE, "cloud_requests": 0, "scopes": scopes,
               "synthetic_examples": permission_examples(),
               "identical_common_systems": len({sha(c["closed_wire"]["messages"][0]) for c in cards.values()}),
               "identical_common_envelopes": len({sha({k:v for k,v in c["closed_wire"].items() if k != "messages"})
                                                  for c in cards.values()}),
               "implementation_hashes": {name: sha((HERE / name).read_bytes())
                                         for name in ("closure_audit.py", "audit_closure.sh", "QUALIFICATION_PROTOCOL.md")}}
    result = {**base, "registration": registration, "summary": summary}
    if action == "register":
        PRIVATE.mkdir(parents=True, mode=0o700, exist_ok=True)
        ext.PROBE.freeze(private_path, result)
        ext.PROBE.freeze(public_path, summary)
    if action == "check":
        require(saved == result and READ(public_path) == summary, "Frozen qualification does not replay")
    print(json.dumps({"registration": registration, "scopes": {
        k: {d: [v["assigned"], v["CLOSED_E"]["fully_graded_endpoints"],
                v["CLOSED_E"]["distinct_unobserved_writer_requests"]] for d, v in group.items()}
        for k, group in scopes.items()}, "all": scopes["all"]["all"]}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    def prohibit_network(event, _):
        if event in ("socket.connect", "socket.connect_ex", "socket.getaddrinfo"):
            raise RuntimeError("The qualification process is offline")
    sys.addaudithook(prohibit_network)
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "register", "check"))
    run(parser.parse_args().action)
