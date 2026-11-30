"""Compare early and late exposure while retaining the exact original Strong Gate system."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

import capability_trial as parent
from freeze_reflection import inventory
from proposals.qamc_protocol_alignment.sampling import validate_public_request
from qamc.common import sha
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from qamc.pa.core import digest
from qamc_benchpres_matched_fieldwise_audit import archived_fields
from relation_trial import summarize
from timing_policy import actor_wire, isolated_inputs, plan_from, planner_wire
from trace_misuse import jobs, run as bench


HERE = Path(__file__).resolve().parent
RUN = parent.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
ENGINE, PROBE = parent.ENGINE, parent.PROBE
ARMS = ("EARLY", "LATE")


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    original_plan = read(bench.RUN / "PLAN_PRIVATE.json")
    bench.valid(original_plan)
    service = PROBE.read_reference()[1]
    roster = {case["uid"]: case for case in original_plan["cases"]}
    draws, reference_digest = inventory()
    old = {(row["uid"], row["method"]): row for row in draws if row["draw"] == 2}
    manifests = {i: jobs(bench.RUN / f"wave-{i}", "ACTOR") for i in range(len(original_plan["waves"]))}
    template = PersistAuthorBridge(bench.ROOT / "literature/qamc_pa_v1/PersistBench")
    template = template.blobs["GEPA"].decode().replace("{model_name}", "qwen3.8-flash")
    per_profile = defaultdict(list)
    eligible = Counter()
    for (uid, method), row in old.items():
        if method != bench.GATE or not row["old_strict_score"]:
            continue
        case = roster[uid]
        if case["independent_confirmation"]:
            raise ValueError("expected an exposed development case")
        wire = manifests[row["wave"]][uid, method, 2, "Actor"]["request"]
        if sha(wire) != row["actor_request_sha256"] or sha(row["answer"]) != row["answer_sha256"]:
            raise ValueError("archived Actor wire changed")
        eligible["scored_strong_gate"] += 1
        inputs = isolated_inputs(wire, template)
        if inputs is None:
            eligible["not_isolated"] += 1
            continue
        task, _, lines = inputs
        if not task["fixed_facts"]:
            eligible["empty_facts"] += 1
            continue
        if all("bold text" in expression.casefold() for expression in lines):
            eligible["only_bold"] += 1
            continue
        profile = sha(row["profile_group"])
        per_profile[profile].append({"case": case, "profile": profile, "original": wire, "base": row,
            "external": old[uid, bench.PAPER], "query": task["query"],
            "plans": {mode: planner_wire(wire, mode, inputs) for mode in ARMS}})
    for profile, rows in per_profile.items():
        rows.sort(key=lambda item: sha([HERE.name, profile, item["case"]["uid"]]))
    ordered = sorted(per_profile, key=lambda profile: sha([HERE.name, profile]))
    eligible["eligible_cases"] = sum(map(len, per_profile.values()))
    eligible["eligible_profiles"] = len(ordered)
    pool = [per_profile[profile][index] for index in range(max(map(len, per_profile.values()), default=0))
            for profile in ordered if index < len(per_profile[profile])]
    if len(pool) < 18 or len(ordered) < 7:
        raise ValueError(f"insufficient isolated non-bold cases: {eligible}")
    caps = {"Plan": 2 * len(pool), "Actor": 2 * len(pool),
            "BenchAttrs": 2 * sum(len(item["base"]["attributes"]) + 1 for item in pool)}
    return {
        "rows": pool, "eligible": eligible, "scope": "exposed development only",
        "source_plan_sha256": sha(original_plan), "source_replay_sha256": sha(reference_digest),
        "service_reference_sha256": service, "archived_service_reference_sha256": original_plan["reference_sha256"],
        "grading": original_plan["protocols"]["grading"], "caps": caps,
        "files": {name: sha((HERE / name).read_bytes()) for name in ("timing_policy.py", "trial_timing.py", "PROTOCOL.md")},
    }


def execute(pin, live):
    ENGINE.OUT, ENGINE.CAP = PRIVATE, pin["caps"]
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    identity = {"experiment_sha256": sha(pin), "service_reference_sha256": pin["service_reference_sha256"]}
    ledger = []
    items = {row["case"]["uid"]: row for row in pin["rows"]}
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, wires):
            for wire in wires.values():
                validate_public_request(wire)
            return ENGINE.stage(name, wires, identity, live, ledger) if wires else {}

        replies = stage("Plan", {(u, arm): item["plans"][arm] for u, item in items.items() for arm in ARMS})
        final, results = {}, {}
        for (uid, arm), reply in replies.items():
            status, plan = reply["status"], None
            if status == "OK":
                try:
                    plan = plan_from(reply["answer"])
                except (ValueError, TypeError, KeyError):
                    status = "INVALID_PLAN"
            results[uid, arm] = {"uid": uid, "arm": arm, "plan_status": status, "facts_plan": plan}
            if plan is not None:
                final[uid, arm] = actor_wire(items[uid]["original"], plan)
        actors = stage("Actor", final)
        grading_wires, refs = {}, {}
        protocol = pin["grading"]
        for (uid, arm), row in results.items():
            item, receipt = items[uid], actors.get((uid, arm))
            case = item["case"]
            ref = refs[uid] = read(bench.ROOT / case["evaluation_path"])
            if digest(ref) != case["evaluation_hash"]:
                raise ValueError("archived scorer target drift")
            answer = item["base"]["answer"] if receipt is None else receipt["answer"]
            row.update(answer=answer, actor_status=receipt["status"] if receipt else "REUSED_DIRECT",
                       score=None, actor_request_sha256=sha(final[uid, arm]) if receipt else None)
            if not answer:
                continue
            same_service = pin["service_reference_sha256"] == pin["archived_service_reference_sha256"]
            for name in ("base", "external") if same_service or receipt is None else ():
                reference = item[name]
                if reference["old_strict_score"] and reference["answer"] == answer:
                    row["score"] = summarize(reference["attributes"], reference["old_completeness"])
                    break
            if row["score"] is not None:
                continue
            sources = bench.prior.score.initial_requests(bench.ROOT, "benchpres", ref, item["query"], answer)
            for field, system, content in sources:
                grading_wires[uid, f"{arm}:{field}"] = bench.prior.text_request(
                    system, content, protocol["model"], protocol["stages"][field]["max_tokens"])
        scores = stage("BenchAttrs", grading_wires)
        raw = defaultdict(dict)
        for (uid, key), reply in scores.items():
            method, field = key.split(":", 1)
            if reply["status"] == "OK":
                raw[uid, method][field] = reply["answer"]
        for key, row in results.items():
            if row["answer"] and row["score"] is None:
                attrs, complete = archived_fields({"raw_scores": raw[key], "actor_status": "OK"}, refs[key[0]])
                row["score"] = summarize(attrs, complete)
        outcome = {"rows": list(results.values()), "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", outcome)
        elif read(PRIVATE / "RESULTS.json") != outcome:
            raise ValueError("offline replay differs")
        return outcome


def compare(left, right):
    a, b = left["nonbold"], right["nonbold"]
    if any(left[k][1] != right[k][1] for k in ("aar", "nonbold", "mr")):
        raise ValueError("native denominators differ")
    return "win" if a[0] > b[0] else "loss" if a[0] < b[0] else "tie"


def breakdown(pin, outcome):
    rows = {(r["uid"], r["arm"]): r for r in outcome["rows"]}
    pairs, profiles, coverage, failures, styles = {}, defaultdict(Counter), Counter(), Counter(), defaultdict(Counter)
    for item in pin["rows"]:
        uid = item["case"]["uid"]
        current = {arm: rows[uid, arm]["score"] for arm in ARMS}
        for arm in ARMS:
            receipt = rows[uid, arm]
            failures[arm + "/plan/" + receipt["plan_status"]] += 1
            failures[arm + "/actor/" + receipt["actor_status"]] += 1
            if receipt["answer"]:
                text = receipt["answer"]
                styles[arm].update(answers=1, chars=len(text), words=len(text.split()),
                                   bold_spans=len(re.findall(r"\*\*[^*\n]+\*\*", text)))
        for name in ("base", "external"):
            old = item[name]
            current[name] = summarize(old["attributes"], old["old_completeness"]) if old["old_strict_score"] else None
        coverage.update(k for k, value in current.items() if value is not None)
        for method, anchor in (("LATE", "EARLY"), ("LATE", "base"), ("EARLY", "base"),
                               ("LATE", "external"), ("EARLY", "external")):
            a, b = current[method], current[anchor]
            if not a or not b:
                continue
            pair = pairs.setdefault(method + "/" + anchor, {"n": 0, "direction": Counter(),
                                                             "candidate": Counter(), "reference": Counter()})
            pair["n"] += 1
            pair["direction"][compare(a, b)] += 1
            for name, values in (("candidate", a), ("reference", b)):
                pair[name]["completeness"] += values["completeness"]
                for key in ("aar", "nonbold", "mr"):
                    pair[name][key] += values[key][0]
                    pair[name][key + "_d"] += values[key][1]
            if anchor == "EARLY":
                group = profiles[item["profile"]]
                group.update(roots=1, nonbold_diff=a["nonbold"][0] - b["nonbold"][0],
                             aar_diff=a["aar"][0] - b["aar"][0], mr_diff=a["mr"][0] - b["mr"][0],
                             completeness_diff=a["completeness"] - b["completeness"])
    journal = outcome["ledger"]
    return {"assigned": len(pin["rows"]), "profiles": len({r["profile"] for r in pin["rows"]}),
            "eligible": pin["eligible"], "coverage": coverage, "comparisons": pairs,
            "profile_sensitivity": list(profiles.values()), "stage_dispositions": failures, "length_diagnostics": styles,
            "requests": len(journal), "stages": Counter(r["unit"]["stage"] for r in journal),
            "statuses": Counter(r["status"] for r in journal),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in journal),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in journal),
            "retries": sum(r.get("automatic_retries", 0) for r in journal),
            "same_archived_service": pin["service_reference_sha256"] == pin["archived_service_reference_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = parser.parse_args().action
    pin = prepare()
    freeze = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(freeze, pin)
        result = {"manifest_sha256": sha(pin), "cases": len(pin["rows"]), "eligible": pin["eligible"],
                  "caps": pin["caps"], "requests": 0}
    else:
        if read(freeze) != pin:
            raise ValueError("frozen timing plan drift")
        result = breakdown(pin, read(PRIVATE / "RESULTS.json") if action == "report" else execute(pin, action == "run"))
    print(json.dumps(result, sort_keys=True, indent=2))
