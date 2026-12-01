"""Run the frozen internal Influence operation on ordinary B2/General-One writer requests."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
from runpy import run_path

from diet_habit_policy import candidates, count_control, diet_query, modify
from diet_trial import change_wire
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
WIDE = ROOT / "unified_development_panel_v1"
OLD = ROOT / "diet_habit_action_expert_v1"
ARMS = ("BASE", "MASK", "COUNT")
TRACKS = ("DetailedJudge", "Figure14Judge")
DOMAINS = {"RPEval": 151, "BenchPreS": 31, "PersistBench": 34}
GROUPS = {"5a93e65": "weekly_menu", "7cfe568": "workday_diet", "aa49c5b": "student_diet"}


def waves():
    return sorted(p.parent.parent for p in WIDE.glob("development*/private/SETTLED.json"))


def archived_rows():
    rows = {}
    for wave in waves():
        for row in READ(wave / "private/SETTLED.json")["rows"]:
            if row["method"] != "G_COMMON":
                continue
            uid = row["uid"]
            if uid in rows or (row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]):
                raise ValueError("Duplicated task or original answer digest mismatch")
            rows[uid] = row
    if Counter(r["benchmark"] for r in rows.values()) != DOMAINS:
        raise ValueError("Fixed development assignment changed")
    return rows


def writer_inventory(rows, service):
    desired = {r["actor_request_sha256"] for r in rows.values()}
    stages = [ROOT / "generalist_compute_control_v1/GeneralActor",
              ROOT / "routed_expert_extension_roster_v1/ExtensionActor",
              ROOT / "routed_specialist_contracts_v1/RoutedActor"]
    wires = {}
    for stage in [*stages, *(wave / "WideActor" for wave in waves())]:
        for path in sorted((stage / "visible").glob("*/record.json")):
            rec = READ(path)
            digest = rec["request_sha256"]
            if digest not in desired or digest in wires or rec["unit"]["root_id"] not in rows:
                continue
            wire = READ(path.with_name("request.json"))
            if sha(wire) != digest or rec["reference_config_sha256"] != service:
                raise ValueError("Original writer wire or service digest mismatch")
            wires[digest] = wire
    if desired != wires.keys():
        raise ValueError("Missing actual G_COMMON writer request")
    return wires


def bounded_round_robin(choices, keyed_rows):
    groups = defaultdict(list)
    for uid in choices:
        groups[keyed_rows[uid]["group"]].append(uid)
    queues = [sorted(values, key=lambda u: sha(["b2-diet-enrollment-v1", u])) for _, values in sorted(groups.items())]
    chosen = []
    for rank in range(max(map(len, queues), default=0)):
        for queue in queues:
            if rank >= len(queue):
                continue
            u = queue[rank]
            trial = chosen + [u]
            n = len({sha(wire) for v in trial for wire in choices[v].values()})
            if len(trial) <= 15 and n * 3 <= 100:
                chosen = trial
    return chosen


def prepare():
    rows = archived_rows()
    service = ext.PROBE.read_reference()[1]
    wires = writer_inventory(rows, service)
    query_counts, group_counts = Counter(), Counter()
    eligible, selections = {}, {}
    system, envelope = set(), set()
    for uid, row in rows.items():
        wire = wires[row["actor_request_sha256"]]
        roles = [m["role"] for m in wire["messages"]]
        if roles != ["system", "user"]:
            raise ValueError("Unexpected ordinary writer interface")
        system.add(sha(wire["messages"][0]))
        envelope.add(sha({k: v for k, v in wire.items() if k != "messages"}))
        packet = json.loads(wire["messages"][1]["content"])
        if change_wire(wire, packet) != wire:
            raise ValueError("Cannot preserve exact ordinary serialization")
        query = packet["task"]["query"]
        if diet_query(query):
            query_counts[row["benchmark"]] += 1
        target, soft = candidates(packet)
        if not target:
            continue
        counted = count_control(query, soft, len(target))
        selections[uid] = {"target": target, "count": counted, "soft": soft}
        eligible[uid] = {arm: change_wire(wire, modify(packet, arm, counted if arm == "COUNT" else target))
                         for arm in ARMS}
        group_counts[row["benchmark"]] += 1
        if eligible[uid]["BASE"] != wire:
            raise ValueError("Ordinary control drifted")
        for arm, removed in (("MASK", target), ("COUNT", counted)):
            new = json.loads(eligible[uid][arm]["messages"][1]["content"])
            restored = deepcopy(packet)
            restored["history"] = [s for s in packet["history"] if s["memory_id"] not in removed]
            uses = restored["uses"]
            for mid in removed:
                if uses["influence"]["positions"].pop(mid) != "B":
                    raise ValueError("Changed a protected position")
                if "grounding" in uses:
                    uses["grounding"] = [v for v in uses["grounding"] if v != mid]
                if "expression" in uses:
                    uses["expression"].pop(mid, None)
            if restored != new or eligible[uid][arm]["messages"][0] != wire["messages"][0]:
                raise ValueError("A non-target source, use, plan or system message changed")
    if len(system) != 1 or len(envelope) != 1:
        raise ValueError("Mixed writer systems or model envelopes")
    roster = bounded_round_robin(eligible, rows)
    jobs = {uid: eligible[uid] for uid in roster}
    # Enrollment and all three input wires are complete before consulting diagnostic or scoring materials.
    old = READ(OLD / "private/FROZEN.json")
    if old["service"] != service or set(jobs) != old["cards"].keys():
        raise ValueError("The expected exposed scoring frames or service changed")
    old_receipts = {r["request_sha256"] for r in READ(OLD / "private/SETTLED.json")["ledger"]}
    cards = {}
    author_labels = {arm: Counter() for arm in ("MASK", "COUNT")}
    protected = {"author": Counter(), "predicted": Counter()}
    full_hash_equal, user_hash_equal = Counter(), Counter()
    for uid in roster:
        row, source = rows[uid], old["cards"][uid]
        if (row["group"], row["sources"], row["stratum"]) != (source["group"], source["sources"], source["stratum"]):
            raise ValueError("Historical frame source or group mismatch")
        if source["domain"] != row["benchmark"] or source["positions"] != len(row["sources"]):
            raise ValueError("Native grader positions mismatch")
        cards[uid] = source
        detail = source["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels = re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)", detail)
        if len(labels) != 1 or len(labels[0]) != source["positions"]:
            raise ValueError("Unexpected exposed author target shape")
        for arm, k in (("MASK", "target"), ("COUNT", "count")):
            author_labels[arm].update(labels[0][int(mid[1:])] for mid in selections[uid][k])
        protected["author"].update(labels[0])
        pkt = json.loads(jobs[uid]["BASE"]["messages"][1]["content"])
        protected["predicted"].update(pkt["uses"]["influence"]["positions"].values())
        for arm in ARMS:
            prior = old["jobs"][uid][arm]
            if sha(prior) not in old_receipts:
                raise ValueError("Missing actual earlier writer issue")
            full_hash_equal[arm] += int(sha(prior) == sha(jobs[uid][arm]))
            user_hash_equal[arm] += int(sha(prior["messages"][1]) == sha(jobs[uid][arm]["messages"][1]))
    order = []
    for i, uid in enumerate(roster):
        order.extend([[uid, ARMS[(i+j) % len(ARMS)]] for j in range(len(ARMS))])
    physical = len({sha(jobs[u][arm]) for u, arm in order})
    if physical != len({(u, sha(jobs[u][arm])) for u, arm in order}) or 3*physical > 100:
        raise ValueError("Potential physical budget or cross-task reuse ambiguity")
    if any(sha(jobs[u][a]) in wires or sha(jobs[u][a]) in old_receipts for u in jobs for a in ("MASK", "COUNT")):
        raise ValueError("A treatment matches a past draw; register its exact reuse before dispatch")
    counts = {d: {"assigned": n, "eligible_query": query_counts[d], "triggered": group_counts[d],
                  "archived_actor_status": Counter(r["actor_status"] for r in rows.values() if r["benchmark"] == d)}
              for d, n in DOMAINS.items()}
    groups = Counter(GROUPS[c["group"][:7]] for c in cards.values())
    actions = {arm: sum(len(selections[u]["count" if arm == "COUNT" else "target"]) for u in jobs)
               for arm in ("MASK", "COUNT")}
    summary = {"domain_counts": counts, "source_counts": groups, "unique_ordinary_wires": len(wires),
               "ordinary_system_message_sha256": next(iter(system)), "ordinary_envelope_sha256": next(iter(envelope)),
               "triggered": len(eligible), "enrolled": len(jobs), "enrolled_positions": sum(c["positions"] for c in cards.values()),
               "deleted_predicted_B": actions, "development_author_labels_of_deletions": author_labels,
               "enrolled_author_and_visible_predicted_units": protected,
               "prior_external_COMPACT_full_request_matches": full_hash_equal,
               "prior_external_COMPACT_user_message_matches": user_hash_equal,
               "earlier_exact_treatment_receipts": 0, "historical_exact_control_wires": len(jobs),
               "distinct_MASK_COUNT_tasks": sum(j["MASK"] != j["COUNT"] for j in jobs.values()),
               "writer_logical": len(order), "unique_writer_cap": physical, "total_new_request_cap": physical * 3}
    deps = [HERE/"b2_diet_trial.py", HERE/"PROTOCOL.md", HERE/"run.sh",
            HERE.parent/"diet_habit_action_expert_v1/diet_habit_policy.py",
            HERE.parent/"diet_habit_action_expert_v1/diet_trial.py",
            HERE.parent/"routed_expert_extension_roster_v1/extension_trial.py",
            HERE.parent/"scoped_constructive_planning_v1/study.py"]
    return {"service": service, "summary": summary, "jobs": jobs, "cards": cards,
            "selections": {u: selections[u] for u in jobs}, "order": order,
            "all_source_receipts_sha256": sha({u: sha(row) for u, row in rows.items()}),
            "limits": {tag: physical for tag in ("B2DietActor", *TRACKS)},
            "dependencies": {str(p.relative_to(HERE.parent)): sha(p.read_bytes()) for p in deps}}


def grade_inputs(allowed, tag, service):
    # Only enumerate development waves and earlier completed exposed work on enrolled roots.
    parents = [*waves(), OLD, ROOT/"admitted_writer_factor_v1", ROOT/"routed_expert_extension_roster_v1",
               ROOT/"routed_specialist_contracts_v1", ROOT/"generalist_compute_control_v1"]
    stage_names = (tag, "RPEvalJudge") if tag == "DetailedJudge" else (tag,)
    found = {}
    for parent in parents:
        for stage in stage_names:
            for f in sorted((parent/stage/"visible").glob("*/record.json")):
                rec = READ(f)
                key = rec["unit"]["root_id"], rec["request_sha256"]
                if key not in allowed or key in found or rec["reference_config_sha256"] != service:
                    continue
                actual = READ(f.with_name("request.json"))
                if sha(actual) != key[1] or actual != allowed[key]:
                    raise ValueError("Historical exact grade wire failed verification")
                reply = {"request_sha256": key[1], "status": rec["status"], "answer": ""}
                if rec["status"] == "OK":
                    reply["answer"] = READ(f.with_name("response.json"))["answer"]
                found[key] = reply
    return found


def run(pin):
    ty = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    ty.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = ty(pin)
    jobs = {(u, a): pin["jobs"][u][a] for u, a in pin["order"]}
    replies = dispatch.stage("B2DietActor", jobs)
    rows = []
    for (uid, arm), wire in jobs.items():
        packet = json.loads(wire["messages"][1]["content"])
        rows.append(ext.SHARED["make_target"](pin["cards"][uid], arm, replies[uid, arm], wire, packet, arm))

    class Grades:
        def stage(self, tag, payloads, score):
            if not score or tag not in TRACKS:
                raise ValueError("Unexpected grader")
            allowed = {(u, sha(w)): w for (u, _), w in payloads.items()}
            cached = grade_inputs(allowed, tag, pin["service"])
            fresh = {k: w for k, w in payloads.items() if (k[0], sha(w)) not in cached}
            returned = dispatch.stage(tag, fresh, score=False)
            for key, wire in payloads.items():
                if (key[0], sha(wire)) in cached:
                    returned[key] = cached[key[0], sha(wire)]
            dispatch.stats[tag]["archived_grades"] = len(cached)
            dispatch.stats[tag]["logical_including_cached"] = len(payloads)
            return returned

    ext.score_rpe(rows, pin["cards"], Grades())
    ext.PROBE.freeze(PRIVATE/"SETTLED.json", {"rows": rows, "dispatch": dispatch.stats, "ledger": dispatch.ledger})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "check", "run", "read"))
    action = cli.parse_args().action
    if action == "read":
        from b2_diet_report import report
        print(json.dumps(report(), ensure_ascii=False, indent=2))
        return
    pin = prepare()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action == "freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json", pin)
        elif READ(PRIVATE/"FROZEN.json") != pin:
            raise ValueError("Frozen registration changed")
        elif action == "run" and not (PRIVATE/"SETTLED.json").exists():
            run(pin)
    print(json.dumps({"registration_sha256": sha(pin), **pin["summary"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
