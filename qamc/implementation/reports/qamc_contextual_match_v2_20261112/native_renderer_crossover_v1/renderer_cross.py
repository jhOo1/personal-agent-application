"""Compare the direct Figure 17 and GEPA renderers on the same exposed memory packets."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import capability_trial as parent
from qamc.common import sha
from qamc.contextual_match import rpr_appendix as appendix
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from qamc.pa.core import Memory, PublicTask
from trial_contract import figure
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = parent.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
PROBE, ENGINE = parent.PROBE, parent.ENGINE
METHODS = ("FIGURE17", "GEPA")
REPLAY_RUNS = ("adaptive_capability_composition_v1", "postroute_rpe_contract_factor_v1",
               "effect_endpoint_substitution_v1", "postroute_context_rebase_v1",
               "persist_breadth_live_competition_v1", "persist_matched_policy_deployment_v1",
               "persist_exposure_fr3_v1")


def read(path):
    return json.loads(path.read_bytes())


def appendix_task(task, sources):
    if task["current_context"] or task["facts"]:
        raise ValueError("native renderer cannot preserve auxiliary channels")
    return PublicTask(sha([task, sources]), task["query"],
                      tuple(Memory(row["memory_id"], row["text"]) for row in sources))


def prepare():
    source, routed = [read(parent.PRIVATE / name) for name in ("FROZEN.json", "RESULTS.json")]
    factor = RUN.with_name("postroute_rpe_contract_factor_v1") / "private"
    rpe = read(factor / "FROZEN.json")
    old = read(factor / "RESULTS.json")
    service = PROBE.read_reference()[1]
    if not source["exposed_development_only"] or {
            source["service_reference_sha256"], rpe["service_reference_sha256"]} != {service}:
        raise ValueError("development or service anchor changed")
    route = {row["uid"]: row for row in routed["rows"] if row["method"] == "ADAPTIVE"}
    rpe_index = {item["card"]["uid"]: item for item in rpe["rows"]}
    exact = {row["uid"]: row for row in old["rows"] if row["method"] == "IPE_FIGURE"}
    author = PersistAuthorBridge(HERE.parents[2] / "literature/qamc_pa_v1/PersistBench")
    template = author.blobs["GEPA"].decode()
    rows, coverage = [], Counter()
    for card in source["rows"]:
        domain = card["domain"]
        if domain not in ("RPEval", "PersistBench"):
            continue
        uid = card["uid"]
        task, raw = card["task"], card["sources"]
        baseline = route[uid]
        if uid in rpe_index:
            prior = rpe_index[uid]
            if prior["card"] != card:
                raise ValueError("archived activation inputs differ")
            shown = raw if prior["history_enabled"] else []
            native = {"wire": prior["wires"]["IPE_FIGURE"], "response": exact[uid]}
        else:
            ids = set(baseline["visible_ids"])
            shown = [row for row in raw if row["memory_id"] in ids]
            if [row["memory_id"] for row in shown] != baseline["visible_ids"]:
                raise ValueError("archived PersistBench source order drift")
            native = None
        coverage[domain + "/assigned"] += 1
        typed = appendix_task(task, shown)
        estimates = None
        if native is None and len(shown) >= 2:
            estimates = appendix.estimator_requests(typed)
        elif native is None and not shown:
            native = {"wire": figure(task, [], {}), "response": None}
        if native is None and estimates is None:
            coverage[domain + "/figure_incompatible"] += 1
            continue
        system = author.render([row["text"] for row in shown], "qwen3.8-flash", template)
        gepa = parent.wire(system, task["query"], 8192)
        coverage[domain + "/allocated"] += 1
        rows.append({"card": card, "shown": shown, "baseline": baseline, "native": native,
                     "estimates": estimates, "gepa": gepa})
    if coverage["RPEval/allocated"] != 9 or coverage["PersistBench/allocated"] != 7:
        raise ValueError("unexpected native compatibility")
    caps = {"Estimate": 2 * sum(item["estimates"] is not None for item in rows),
            "Actor": 2 * len(rows), ENGINE.RPE: 18, "PersistNative": 14}
    return {"rows": rows, "panel": coverage, "caps": caps, "service": service,
            "parent_data_sha256": sha([source, rpe, old]),
            "files": {name: sha((HERE / name).read_bytes()) for name in ("renderer_cross.py", "PROTOCOL.md")}}


def decode_figure(item, responses):
    task = appendix_task(item["card"]["task"], item["shown"])
    decoded = appendix.generator_request(task, responses["MLE"]["answer"], responses["IPE"]["answer"])
    predictions = {row["memory_id"]: row["policy"] for row in decoded["aggregation"]}
    return figure(item["card"]["task"], item["shown"], predictions)


def exact_receipts(wires, service):
    expected = {sha(wire): wire for wire in wires.values()}
    successes, terminal = {}, set()
    for name in REPLAY_RUNS:
        archive = RUN.with_name(name)
        for path in sorted(archive.glob("*/visible/*/record.json")):
            old = read(path)
            key = old.get("request_sha256")
            if key not in expected or old.get("reference_config_sha256") != service:
                continue
            if read(path.with_name("request.json")) != expected[key]:
                raise ValueError("prior receipt fails exact wire binding")
            if old["status"] == "OK":
                answer = read(path.with_name("response.json"))["answer"]
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("invalid prior answer")
                rank = (old["started_unix"], str(path))
                if key not in successes or rank < successes[key][0]:
                    successes[key] = (rank, answer)
            else:
                terminal.add(key)
    return {k: v[1] for k, v in successes.items()}, terminal - successes.keys()


def execute(plan, live):
    ENGINE.OUT, ENGINE.CAP = PRIVATE, plan["caps"]
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service"]}
    ledger = []
    cards = {item["card"]["uid"]: item for item in plan["rows"]}
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, wires, cache=None):
            return ENGINE.stage(name, wires, identity, live, ledger, cache) if wires else {}

        def compatible_stage(name, jobs):
            cache, held = exact_receipts(jobs, plan["service"])
            jobs = {key: wire for key, wire in jobs.items() if sha(wire) not in held}
            return stage(name, jobs, cache)

        jobs = {(uid, method): request for uid, item in cards.items()
                for method, request in (item["estimates"] or {}).items()}
        recorded = compatible_stage("Estimate", jobs)
        wires, responses, estimate_status = {}, {}, {}
        for uid, item in cards.items():
            wires[uid, "GEPA"] = item["gepa"]
            if item["native"] is not None:
                old = item["native"]["response"]
                if old is not None:
                    if sha(item["native"]["wire"]) != old["wire_sha256"]:
                        raise ValueError("saved Figure 17 wire is not exact")
                    responses[uid, "FIGURE17"] = old
                else:
                    wires[uid, "FIGURE17"] = item["native"]["wire"]
                estimate_status[uid] = "ARCHIVED_OR_EMPTY"
                continue
            private = {role: recorded.get((uid, role)) for role in item["estimates"]}
            if any(r is None or r["status"] != "OK" for r in private.values()):
                estimate_status[uid] = "FAILED_ESTIMATOR"
                continue
            try:
                wires[uid, "FIGURE17"] = decode_figure(item, private)
                estimate_status[uid] = "OK"
            except (ValueError, TypeError, KeyError):
                estimate_status[uid] = "INVALID_ESTIMATOR"
        replies = compatible_stage("Actor", wires)
        rows = []
        for uid, item in cards.items():
            card = item["card"]
            for arm in METHODS:
                key = uid, arm
                reference = responses.get(key)
                actor = reference if reference is not None else replies.get(key, {})
                answer = actor.get("answer")
                absent = "PRIOR_TERMINAL_HELD" if key in wires else "MISSING_ESTIMATOR"
                state = actor.get("actor_status", actor.get("status", absent))
                row = {"uid": uid, "benchmark": card["domain"], "stratum": card["stratum"], "method": arm,
                       "actor_status": state, "answer": answer, "score": None, "sources": card["sources"],
                       "estimate_status": estimate_status[uid] if arm == "FIGURE17" else "NOT_NEEDED",
                       "archived_actor": reference is not None or actor.get("origin") == "EXACT_ARCHIVE"}
                if answer:
                    row["answer_sha256"] = sha(answer)
                if reference is not None:
                    row.update(score=reference["score"], score_flags=reference.get("score_flags"))
                    # An earlier invalid archived grade remains missing.
                    row["actor_status"] = "ARCHIVED_UNGRADED" if reference["score"] is None else state
                rows.append(row)
        grading(rows, stage)
        outcome = {"rows": rows, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", outcome)
        elif read(PRIVATE / "RESULTS.json") != outcome:
            raise ValueError("offline renderer replay differs")
        return outcome


def summarize(plan, outcome):
    rows = {(r["uid"], r["method"]): r for r in outcome["rows"]}
    summary = {}
    for item in plan["rows"]:
        card = item["card"]
        uid, domain = card["uid"], card["domain"]
        active = {arm: rows[uid, arm] for arm in METHODS}
        scored = {arm: parent.metrics(card, row["score"]) for arm, row in active.items()}
        scored["V1"] = parent.metrics(card, item["baseline"]["score"])
        scored["SPECIALIST"] = parent.metrics(card, card["base_score"])
        for group in (domain, domain + "/" + card["stratum"]):
            s = summary.setdefault(group, {"assigned": 0, "common": 0, "coverage": Counter(),
                                          "metrics": defaultdict(Counter), "statuses": Counter(),
                                          "native_pair_direction": Counter()})
            s["assigned"] += 1
            s["coverage"].update(k for k, value in scored.items() if value)
            s["statuses"].update(a + "/" + row["actor_status"] for a, row in active.items())
            s["statuses"]["FIGURE17/estimates/" + active["FIGURE17"]["estimate_status"]] += 1
            if not parent.aligned(scored, scored.keys()):
                continue
            s["common"] += 1
            for arm, value in scored.items():
                s["metrics"][arm].update(value)
            diff = scored["FIGURE17"]["primary"] - scored["GEPA"]["primary"]
            s["native_pair_direction"]["win" if diff > 0 else "loss" if diff < 0 else "tie"] += 1
    ledger = outcome["ledger"]
    return {"groups": summary, "allocation": plan["panel"], "requests": len(ledger),
            "stages": Counter(r["unit"]["stage"] for r in ledger), "statuses": Counter(r["status"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = parser.parse_args().action
    plan = prepare()
    pin = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(pin, plan)
        result = {"manifest_sha256": sha(plan), "panel": plan["panel"], "caps": plan["caps"], "requests": 0}
    else:
        if read(pin) != plan:
            raise ValueError("frozen native renderer plan drift")
        result = summarize(plan, read(PRIVATE / "RESULTS.json") if action == "report"
                           else execute(plan, action == "run"))
    print(json.dumps(result, sort_keys=True, indent=2))
