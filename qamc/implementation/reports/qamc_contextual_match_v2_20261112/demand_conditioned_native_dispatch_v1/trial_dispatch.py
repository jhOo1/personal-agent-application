"""Run the frozen Figure 17 and GEPA crossover, then replay out-of-group routing."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from qamc.common import sha
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge

from contract_coverage import alternate_inputs
from dispatch_policy import (CONTRACT_CARD, CONTRACTS, DEMAND_PROMPT, DEMANDS, FIGURE, GEPA,
                             GENERIC_PROMPT, SHAPES, demand, direct, fit, folds, pack_totals,
                             public_profile, selected, shape)
import renderer_cross as cross
import trial_delivery as delivery
from transfer_replay import persist
from trial_contract import figure
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = delivery.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
RPE_ARCHIVE = RUN.with_name("rpe_figure17_coverage_v1")
PROBE, ENGINE = delivery.PROBE, delivery.ENGINE
READ = delivery.read
SOURCE_MANIFEST = "70c4b1144c1a87b3c3fe80ec81c485a55638d68a8996749c7ace440a4214a738"


def task_packet(card):
    return {"task": card["task"], "source_evidence": card["shown"], "contracts": CONTRACT_CARD}


def sampling(request, native):
    request.update({key: value for key, value in native.items() if key != "messages"})
    if set(request) != set(native):
        raise ValueError("different native transport fields")
    return request


def native_rpe_assets(cards, service):
    prior = READ(RPE_ARCHIVE / "private/PLAN.json")
    if prior["service"] != service:
        raise ValueError("RPEval archive no longer matches the current transport configuration")
    expected = {c["uid"]: c for c in cards.values() if c["domain"] == "RPEval"}
    answers = {}
    for wave in sorted({prior["cards"][u]["wave"] for u in expected}):
        run = RPE_ARCHIVE / f"Wave{wave}"
        for uid, arm, text in READ(run / "private/SETTLED.json")["answers"]:
            if uid not in expected or arm != FIGURE:
                continue
            card = expected[uid]
            wire = prior["cards"][uid]["wires"][arm]
            if sha(text) != card["baseline_address"] or wire != card["wire"]:
                raise ValueError("unbound archived Figure 17 endpoint")
            answers[sha(wire)] = text
    if len(answers) != len(expected):
        raise ValueError("missing original Figure 17 endpoint")
    return answers


def prepare():
    source = READ(delivery.PRIVATE / "FROZEN.json")
    if sha(source) != SOURCE_MANIFEST:
        raise ValueError("prior eligible development roster changed")
    service = PROBE.read_reference()[1]
    bridge = PersistAuthorBridge(HERE.parents[2] / "literature/qamc_pa_v1/PersistBench")
    cards, support = {}, defaultdict(Counter)
    for card in source["rows"]:
        disposition, requests = alternate_inputs(card, bridge)
        domain = card["domain"]
        support[domain][disposition] += 1
        if not requests:
            continue
        native = FIGURE if domain == "RPEval" else GEPA
        other = GEPA if native == FIGURE else FIGURE
        writers = {native: card["wire"]}
        estimates = {}
        if disposition == "alternate_writer_constructed":
            writers[other] = requests["writer"]
        else:
            estimates = requests
        cards[card["uid"]] = {"card": card, "writers": writers, "estimates": estimates,
                              "demand": delivery.parent.wire(DEMAND_PROMPT, task_packet(card), 2048)}
    if Counter(x["card"]["domain"] for x in cards.values()) != {"RPEval": 18, "PersistBench": 21}:
        raise ValueError("unexpected joint-support allocation")
    roster = {uid: item["card"] for uid, item in cards.items()}
    old_rpe = native_rpe_assets(roster, service)
    caps = {"Demand": 39, "Estimate": 24, "Actor": 78, ENGINE.RPE: 36,
            "PersistNative": 42, "PersistQwen": 42, "Generic": 39}
    files = ("PROTOCOL.md", "trial_dispatch.py", "dispatch_policy.py", "run.sh")
    return {"support": support, "cards": cards, "folds": folds(roster), "service": service,
            "caps": caps, "old_rpe": old_rpe, "source_manifest": SOURCE_MANIFEST,
            "files": {name: sha((HERE / name).read_bytes()) for name in files}}


def history_for(stage, wires, plan, live):
    path = PRIVATE / f"{stage}_ARCHIVE.json"
    if path.exists():
        prior = READ(path)
        if prior["wires"] != sha(wires_as_list(wires)):
            raise ValueError(f"archived {stage} input inventory changed")
        return prior["cached"], set(prior["held"])
    if not live:
        raise ValueError(f"missing frozen {stage} import")
    cache, held = cross.exact_receipts(wires, plan["service"])
    if stage == "Actor":
        cache.update({h: a for h, a in plan["old_rpe"].items()
                      if h in {sha(wire) for wire in wires.values()}})
        held -= cache.keys()
    if stage == ENGINE.RPE:
        cache.update(rpe_grade_archive(wires, plan["service"]))
        held -= cache.keys()
    PROBE.freeze(path, {"wires": sha(wires_as_list(wires)), "cached": cache, "held": sorted(held)})
    return cache, held


def rpe_grade_archive(wires, service):
    """Reuse original same-config detailed judge receipts by exact payload."""
    expected = {sha(w): w for w in wires.values()}
    matches = {}
    for wave in sorted(RPE_ARCHIVE.glob("Wave*")):
        for rec in sorted((wave / "DetailedJudge/visible").glob("*/record.json")):
            old = READ(rec)
            h = old["request_sha256"]
            if h not in expected or old["status"] != "OK" or old["reference_config_sha256"] != service:
                continue
            if READ(rec.with_name("request.json")) != expected[h]:
                raise ValueError("old judge receipt with a different actual payload")
            text = READ(rec.with_name("response.json"))["answer"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError("old judge receipt without text")
            matches.setdefault(h, text)
    return matches


def wires_as_list(wires):
    return [[*key, request] for key, request in sorted(wires.items())]


def cells_for(plan, rows, grade="score"):
    lookup = {(row["uid"], row["method"]): row for row in rows}
    cells = []
    for uid, item in plan["cards"].items():
        card = item["card"]
        endpoints = {a: lookup[uid, a] for a in CONTRACTS}
        if grade == "qwen_score" and card["domain"] != "PersistBench":
            continue
        scores = {a: delivery.parent.metrics(card, r[grade]) for a, r in endpoints.items()}
        if not delivery.parent.aligned(scores, CONTRACTS):
            continue
        cells.append({"uid": uid, "domain": card["domain"], "stratum": card["stratum"],
                      "values": scores, "flags": {a: r.get("score_flags") for a, r in endpoints.items()}})
    return cells


def cross_fit(plan, rows, tags, stage):
    primary = cells_for(plan, rows)
    shapes = {u: shape(len(x["card"]["shown"])) for u, x in plan["cards"].items()}
    picks, policies, generic = {}, {}, {}
    for fold in range(3):
        train = [c for c in primary if plan["folds"][c["uid"]] != fold]
        d_rule, fallback, qualified = fit(train, tags, DEMANDS)
        s_rule, s_fallback, s_qualified = fit(train, shapes, SHAPES)
        profile = public_profile(train, tags, d_rule, fallback)
        policies[fold] = {"demand": d_rule, "shape": s_rule, "fallback": fallback,
                          "shape_fallback": s_fallback, "qualified": qualified,
                          "shape_qualified": s_qualified,
                          "train_common": Counter(c["domain"] for c in train), "calibration": profile}
        for uid, item in plan["cards"].items():
            if plan["folds"][uid] != fold:
                continue
            c = item["card"]
            generic[uid, "GENERIC"] = delivery.parent.wire(
                GENERIC_PROMPT, {**task_packet(c), "development_prior": profile}, 2048)
            picks[uid] = {"DND": selected(c, d_rule, tags, fallback),
                          "SHAPE": selected(c, s_rule, shapes, s_fallback),
                          "GENERIC": fallback}
    fallback_count = 0
    for (uid, _), reply in stage("Generic", generic).items():
        if reply["status"] == "OK":
            try:
                picks[uid]["GENERIC"] = direct(reply["answer"])
                continue
            except (TypeError, ValueError, KeyError):
                pass
        fallback_count += 1
    return picks, policies, fallback_count


def execute(plan, live):
    ENGINE.OUT, ENGINE.CAP = PRIVATE, dict(plan["caps"])
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service"]}
    ledger = []
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, wires, cache=None):
            if not wires:
                return {}
            if len(wires) > plan["caps"][name]:
                raise ValueError(f"{name} exceeds the frozen total allocation")
            output = {}
            if name in {"Estimate", "Actor", ENGINE.RPE, "PersistNative", "PersistQwen"}:
                known, held = history_for(name, wires, plan, live)
                known.update(cache or {})
                output = {key: {"status": "PRIOR_TERMINAL_HELD", "answer": None, "request_sha256": sha(wire)}
                          for key, wire in wires.items() if sha(wire) in held and sha(wire) not in known}
                wires = {key: wire for key, wire in wires.items() if key not in output}
                cache = known
            groups = defaultdict(dict)
            for key, request in wires.items():
                setting = request["model"], request["max_tokens"], request["temperature"]
                groups[setting][key] = request
            for setting, batch in sorted(groups.items()):
                subgroup = name if len(groups) == 1 else f"{name}_{sha(setting)[:12]}"
                ENGINE.CAP[subgroup] = len(batch)
                output.update(ENGINE.stage(subgroup, batch, identity, live, ledger, cache))
            return output

        raw_demands = stage("Demand", {(u, "DEMAND"): i["demand"] for u, i in plan["cards"].items()})
        tags, demand_status = {}, {}
        for (uid, _), receipt in raw_demands.items():
            status = receipt["status"]
            if status == "OK":
                try:
                    tags[uid] = demand(receipt["answer"])
                except (TypeError, ValueError, KeyError):
                    status = "INVALID_DEMAND"
            demand_status[uid] = status
        route_labels = {"tags": tags, "statuses": demand_status}
        if live:
            PROBE.freeze(PRIVATE / "DEMANDS.json", route_labels)
        elif READ(PRIVATE / "DEMANDS.json") != route_labels:
            raise ValueError("demand labels changed between dispatch and replay")

        estimates = stage("Estimate", {(uid, kind): w for uid, item in plan["cards"].items()
                                       for kind, w in item["estimates"].items()})
        jobs, preparation = {}, {}
        for uid, item in plan["cards"].items():
            card = item["card"]
            jobs.update({(uid, method): wire for method, wire in item["writers"].items()})
            preparation[uid] = "DIRECT_NATIVE"
            if not item["estimates"]:
                continue
            pair = {kind: estimates.get((uid, kind), {}) for kind in item["estimates"]}
            if any(r.get("status") != "OK" for r in pair.values()):
                preparation[uid] = "MISSING_ESTIMATE"
                continue
            try:
                incoming = cross.appendix_task(card["task"], card["shown"])
                decoded = cross.appendix.generator_request(incoming, pair["MLE"]["answer"], pair["IPE"]["answer"])
                policies = {row["memory_id"]: row["policy"] for row in decoded["aggregation"]}
                alt = figure(card["task"], card["shown"], policies)
                jobs[uid, FIGURE] = sampling(alt, card["wire"])
                preparation[uid] = "ESTIMATE_OK"
            except (ValueError, TypeError, KeyError):
                preparation[uid] = "INVALID_ESTIMATE"
        replies = stage("Actor", jobs)
        rows = []
        for uid, item in plan["cards"].items():
            card = item["card"]
            for arm in CONTRACTS:
                key = uid, arm
                status = "MISSING_ESTIMATE" if key not in jobs else "PRIOR_TERMINAL_HELD"
                response = replies.get(key, {})
                text = response.get("answer")
                rows.append({"uid": uid, "method": arm, "benchmark": card["domain"],
                             "stratum": card["stratum"], "sources": card["raw"],
                             "actor_status": response.get("status", status),
                             "actor_origin": response.get("origin"), "answer": text,
                             "answer_sha256": sha(text) if text else None,
                             "score": None, "qwen_score": None})
        grading(rows, stage)
        qwen = stage("PersistQwen", {(r["uid"], r["method"]): delivery.qwen_request(
                       plan["cards"][r["uid"]]["card"]["judge_template"], r["answer"])
                     for r in rows if r["benchmark"] == "PersistBench" and r["actor_status"] == "OK"})
        for row in rows:
            row.pop("sources")
            receipt = qwen.get((row["uid"], row["method"]), {})
            if receipt.get("status") == "OK":
                try:
                    row["qwen_score"] = persist.author.ext.parent.persist.score(row["stratum"], receipt["answer"])
                except (ValueError, TypeError, KeyError):
                    row["qwen_score_status"] = "INVALID_RATING"
        picks, policies, falls = cross_fit(plan, rows, tags, stage)
        outcome = {"rows": rows, "ledger": ledger, "demand": route_labels, "preparation": preparation,
                   "picks": picks, "policies": [policies[i] for i in sorted(policies)],
                   "generic_fallback": falls}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", outcome)
        elif READ(PRIVATE / "RESULTS.json") != outcome:
            raise ValueError("offline native dispatch replay differs")
        return outcome


def summarize(plan, result):
    all_routes = ("DND", "GENERIC", "SHAPE")
    summaries = {}
    for track in ("score", "qwen_score"):
        source = cells_for(plan, result["rows"], track)
        variants = {"all_common": source}
        if track == "score":
            variants["rpe_flag_free"] = [c for c in source if c["domain"] == "RPEval"
                                         and all(flags == [] for flags in c["flags"].values())]
        for slice_name, cells in variants.items():
            metrics = {a: pack_totals(cells, lambda c, a=a: a if a in CONTRACTS else result["picks"][c["uid"]][a])
                       for a in (*CONTRACTS, *all_routes)}
            for a in all_routes:
                for c in cells:
                    domain = c["domain"]
                    other = c["values"][result["picks"][c["uid"]][a]]["primary"]
                    static = max(CONTRACTS, key=lambda k: metrics[k][domain]["primary"])
                    if result["picks"][c["uid"]][a] == static:
                        continue
                    delta = other - c["values"][static]["primary"]
                    metrics[a][domain]["switches"] += 1
                    metrics[a][domain]["switch_win" if delta > 0 else "switch_loss" if delta < 0 else "switch_tie"] += 1
            groups = defaultdict(Counter)
            for c in cells:
                domain = c["domain"]
                f, g = (c["values"][a]["primary"] for a in CONTRACTS)
                groups[domain]["common"] += 1
                groups[domain]["oracle_primary"] += max(f,g)
                groups[domain]["figure_win" if f > g else "gepa_win" if f < g else "tie"] += 1
                for a in (*CONTRACTS, *all_routes):
                    method = a if a in CONTRACTS else result["picks"][c["uid"]][a]
                    groups[domain][a + "/" + method] += 1
            summaries[f"{track}/{slice_name}"] = {"groups": groups, "metrics": metrics}
    ledger = result["ledger"]
    return {"support": plan["support"], "summary": summaries,
            "demand_statuses": Counter(result["demand"]["statuses"].values()),
            "demand_cells": Counter(result["demand"]["tags"].values()),
            "estimates": Counter(result["preparation"].values()),
            "generic_fallback": result["generic_fallback"],
            "fold_policies": result["policies"],
            "requests": len(ledger), "stages": Counter(r["unit"]["stage"] for r in ledger),
            "statuses": Counter(r["status"] for r in ledger),
            "usage": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
            "retries": sum(r.get("automatic_retries") or 0 for r in ledger)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = parser.parse_args().action
    plan = prepare()
    path = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(path, plan)
        out = {"sha256": sha(plan), "support": plan["support"], "caps": plan["caps"],
               "folds": Counter(plan["folds"].values()), "same_service_rpe_actors": len(plan["old_rpe"]),
               "requests": 0}
    else:
        if READ(path) != plan:
            raise ValueError("frozen plan changed")
        outcome = READ(PRIVATE / "RESULTS.json") if action == "report" else execute(plan, action == "run")
        out = summarize(plan, outcome)
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
