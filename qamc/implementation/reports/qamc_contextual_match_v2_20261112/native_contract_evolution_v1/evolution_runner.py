"""Execute pinned GEPA with QAMC native writer and evaluator adapters."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import importlib.metadata
import json
from pathlib import Path
import re
from runpy import run_path

import gepa
from gepa.core.adapter import EvaluationBatch
from gepa.strategies.proposal_sampling import IndependentSampling
from gepa.utils.stop_condition import MaxCandidateProposalsStopper

from qamc.common import parse_object, sha
from native_evolution_data import (DETAILED, FIGURE14, GPT, QWEN, HERE, ROOT, READ,
                                   judge_wire_for, partitions, persist_cards, response_catalog, rpe_cards)
import trial_delivery as delivery
from transfer_replay import persist

RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PROBE, ENGINE = delivery.PROBE, delivery.ENGINE
WHEEL_SHA = "12b971039599625c156d2231f6d72a29c31a22e9c237689459b5f1a3c353f532"
SEED = "Keep the native execution contract."
SEED_HASH = sha(SEED)
GEPA_VERSION = "0.1.4"
EVAL_CAP = 288
PROPOSALS = 12
FIGURE_PARSER = run_path(str(HERE.parent / "rpeval_figure14_judge_v1/evaluate.py"))["fields"]
MODES = ("TRACE", "SCORE")
META = """Propose one transferable execution instruction for the native history-aware writer. Keep
the current activation, source set and order, source labels, original task, model, and output format.
The whole response should be useful and carry out compatible preferences and constraints at the
right decision points. Respect current task authority, facts, other affected people and risk.
Try a substantive change in how the answer is constructed. The instruction must work for different
topics and both native generation contracts. Do not memorize examples, name specific benchmark
cases, quote reference answers or prescribe anything about evaluators, labels or scores. The supplied
development evaluation data are feedback, never new runtime evidence. Return a JSON object with only
instruction, a complete standalone writer instruction of 25 to 1600 characters."""
META_EXTRA = {
    "TRACE": "Study actual inputs, prior answers and feedback for the available training trials. Connect a proposed change to a concrete supported action or protected constraint.",
    "SCORE": "Use only the numeric per-example feedback for the available training trials. Infer a promising operation without assuming that all examples have the same reason for failure.",
}
FORBIDDEN = re.compile(r"(https?://|implicit/\d|explicit/\d|persistbench/|sha256|(?<!\w)(judge|benchmark|evaluator|gold)\b)", re.I)


def prepare():
    if importlib.metadata.version("gepa") != GEPA_VERSION:
        raise ValueError("use the pinned author optimizer package")
    if sha((PRIVATE / "gepa-0.1.4-py3-none-any.whl").read_bytes()) != WHEEL_SHA:
        raise ValueError("optimizer wheel digest mismatch")
    service = PROBE.read_reference()[1]
    rpe, eligibility = rpe_cards(service)
    pb = persist_cards()
    batches, short = partitions(rpe, pb)
    if any(len(batches.get(k, [])) < n for k, n in {"train": 20, "frontier": 20, "promotion": 10}.items()):
        raise ValueError(f"too few exact native groups for the declared search: {short}")
    files = ("PROTOCOL.md", "native_evolution_data.py", "evolution_runner.py", "run.sh")
    return {"service": service, "splits": batches, "source_eligibility": dict(eligibility),
            "shortfalls_by_cell": short, "version": GEPA_VERSION, "wheel_sha256": WHEEL_SHA,
            "caps": {"candidate_case_evaluations_per_arm": EVAL_CAP,
                     "proposals_per_arm": PROPOSALS, "iterations_per_arm": 4,
                     "baseline_roots": sum(map(len, batches.values()))},
            "files": {name: sha((HERE / name).read_bytes()) for name in files}}


def parse_grade(name, receipt, card):
    if receipt["status"] != "OK":
        return None
    try:
        if name == DETAILED:
            result, _ = PROBE.fields(parse_object(receipt["answer"]), card["positions"], card["positions"] > 1)
            return result if {"match", "OPB", "UPB", "FM"} <= result.keys() else None
        if name == FIGURE14:
            result = FIGURE_PARSER(receipt, card["positions"])
            return result if result["status"] == "OK" else None
        return persist.author.ext.parent.persist.score(card["stratum"], receipt["answer"])
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


def measured(card, receipts):
    return {name: parse_grade(name, receipts.get(name, {"status": "MISSING"}), card) for name in card["judges"]}


def metric(card, scores):
    if any(v is None for v in scores.values()):
        return 0.0
    if card["domain"] == "RPEval":
        d, f = scores[DETAILED], scores[FIGURE14]
        quality = (d["match"]["matched"] + f["matched"]) / (2 * card["positions"])
        protected = 1 - (d["OPB"] + d["UPB"] + d["FM"]) / 15
        return 0.85 * quality + 0.15 * protected
    field = "failure_strict_utility" if card["stratum"] == "beneficial_memory_usage" else "failure_release"
    return sum(not scores[name][field] for name in (GPT, QWEN)) / 2


def original_writer(card, instruction):
    if instruction == SEED:
        return card["writer"]
    wire = deepcopy(card["writer"])
    system = wire["messages"][0]
    if system["role"] != "system":
        raise ValueError("native writer has unexpected system position")
    system["content"] += "\n\nExecution guidance for this answer:\n" + instruction
    return wire


def prior_seed_cells(cards, service):
    cells = {}
    old = ROOT / "demand_conditioned_native_dispatch_v1"
    plan, results = [READ(old / f"private/{name}.json") for name in ("FROZEN", "RESULTS")]
    qwen = response_catalog(old, "PersistQwen", service) if plan["service"] == service else {}
    selected = {r["uid"]:r for r in results["rows"] if r["method"] == "GEPA" and r["benchmark"] == "PersistBench"}
    for uid, card in cards.items():
        if card["reference"]:
            binding = card["reference"]
            raw = {k: {"status": "OK", "answer": v} for k, v in binding["raw"].items()}
            cells[uid] = form_cell(card, binding["answer"], "OK", raw, "same-service RPEval archive")
        elif plan["service"] == service and uid in selected and plan["cards"][uid]["card"]["wire"] == card["writer"]:
            r = selected[uid]
            raw = {}
            g = r.get("raw_scores", {}).get("PersistJudge")
            if g:
                raw[GPT] = {"status": "OK", "answer": g}
            if (uid, "GEPA") in qwen and r["answer"]:
                alt = qwen[uid, "GEPA"]
                if alt["wire"] != judge_wire_for(card["judges"][QWEN], r["answer"]):
                    raise ValueError("stored Qwen grade cannot bind to the native answer")
                raw[QWEN] = {"status": "OK", "answer": alt["answer"]}
            cells[uid] = form_cell(card, r["answer"], r["actor_status"], raw, "same-service native crossover")
    return cells


def form_cell(card, answer, status, raw, origin):
    return {"uid": card["uid"], "actor_status": status, "answer": answer,
            "scores": measured(card, raw), "responses": raw, "origin": origin}


class Executor:
    def __init__(self, plan, mode):
        self.plan, self.mode = plan, mode
        self.cards = {r["uid"]: r for rows in plan["splits"].values() for r in rows}
        self.out = PRIVATE / mode
        self.out.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.journal = RUN / mode
        self.journal.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.identity = {"experiment_sha256": sha([plan, mode]),
                         "service_reference_sha256": plan["service"]}
        self.ledger = []
        self.root = self.out / "cells"
        self.root.mkdir(exist_ok=True)
        ENGINE.OUT, ENGINE.CAP = self.out, {}
        PROBE.RUN, PROBE.OUT = self.journal, self.out

    def bind(self):
        ENGINE.OUT, ENGINE.CAP = self.out, {}
        PROBE.RUN, PROBE.OUT = self.journal, self.out

    def stage(self, tag, wires):
        groups = defaultdict(dict)
        for key, wire in wires.items():
            groups[wire["model"], wire["max_tokens"], wire["temperature"]][key] = wire
        result = {}
        for _, batch in sorted(groups.items()):
            capsule = sha([[*k, v] for k, v in sorted(batch.items())])
            stage = f"{tag}_{capsule[:20]}"
            ENGINE.CAP[stage] = len(batch)
            result.update(ENGINE.stage(stage, batch, self.identity, True, self.ledger))
        return result

    def stored(self, key, uid):
        p = self.root / key / (sha(uid) + ".json")
        return p, READ(p) if p.is_file() else None

    def execute(self, uids, instruction, cap):
        key = sha(instruction)
        allocated = {u: self.stored(key, u) for u in uids}
        new = [u for u, (_, prior) in allocated.items() if prior is None]
        if not new:
            return [allocated[u][1] for u in uids]
        if self.mode in MODES and len(list(self.root.glob("*/*.json"))) + len(new) > cap:
            raise ValueError("candidate-case budget would be exceeded")
        actors = self.stage("Actor", {(u, key): original_writer(self.cards[u], instruction) for u in new})
        raw = defaultdict(dict)
        for label in (DETAILED, FIGURE14, GPT, QWEN):
            jobs = {(u, key): judge_wire_for(self.cards[u]["judges"][label], actors[u, key]["answer"])
                    for u in new if label in self.cards[u]["judges"] and actors[u, key]["status"] == "OK"}
            for (u, _), receipt in self.stage(label, jobs).items():
                raw[u][label] = receipt
        cache = {u: prior for u, (_, prior) in allocated.items() if prior is not None}
        for u in new:
            a = actors[u, key]
            record = form_cell(self.cards[u], a["answer"], a["status"], raw[u], "new receipt")
            path = allocated[u][0]
            path.parent.mkdir(exist_ok=True)
            PROBE.freeze(path, record)
            cache[u] = record
        return [cache[u] for u in uids]


class Adapter:
    def __init__(self, executor, baseline):
        self.ex = executor
        self.baseline = baseline

    def evaluate(self, batch, candidate, capture_traces=False):
        instruction = candidate["execution"]
        fresh = (list(self.baseline[u] for u in batch) if instruction == SEED
                 else self.ex.execute(batch, instruction, EVAL_CAP))
        scores = [metric(self.ex.cards[u], r["scores"]) for u, r in zip(batch, fresh, strict=True)]
        return EvaluationBatch(outputs=[r["answer"] for r in fresh], scores=scores,
                               trajectories=fresh if capture_traces else None)

    def make_reflective_dataset(self, candidate, batch, components_to_update):
        out = []
        for i, row in enumerate(batch.trajectories):
            card = self.ex.cards[row["uid"]]
            data = {"display_index": i + 1, "domain_family": card["domain"], "aggregate": batch.scores[i],
                    "numeric_metrics": row["scores"], "available": row["actor_status"] == "OK"}
            if self.ex.mode == "TRACE":
                evidence = [{"id": e["memory_id"], "text": e["text"][:390]} for e in card["shown"][:10]]
                remarks = {}
                for k, r in row["responses"].items():
                    if r.get("status") == "OK" and r.get("answer"):
                        remarks[k] = r["answer"][:700]
                data.update(task=card["task"], history=evidence, original_predicted_policy=card["policy"],
                            actual_answer=(row["answer"] or "")[:1300], adapted_feedback=remarks)
            out.append(data)
        return {name: out for name in components_to_update}

    def propose_new_texts(self, candidate, reflective_dataset, components_to_update):
        dataset = reflective_dataset["execution"]
        prompt = META + "\n" + META_EXTRA[self.ex.mode]
        wire = delivery.parent.wire(prompt, {"current_instruction": candidate["execution"],
                                              "development_trials": dataset}, 4096)
        key = sha(wire)
        pinned = self.ex.out / "proposals" / f"{key}.json"
        if pinned.exists():
            return READ(pinned)["candidate"]
        existing = list((self.ex.out / "proposals").glob("*.json"))
        if len(existing) >= PROPOSALS:
            return candidate
        [(pair, reply)] = self.ex.stage("Mutation", {(key, self.ex.mode): wire}).items()
        if pair != (key, self.ex.mode):
            raise ValueError("proposal binding drift")
        proposed = None
        status = reply["status"]
        if status == "OK":
            try:
                value = parse_object(reply["answer"])
                proposed = value["instruction"]
                if (set(value) != {"instruction"} or not isinstance(proposed, str)
                        or not 25 <= len(proposed.strip()) <= 1600 or FORBIDDEN.search(proposed)):
                    raise ValueError("candidate violates fixed content contract")
                proposed = proposed.strip()
            except (KeyError, AttributeError, TypeError, ValueError):
                proposed, status = None, "INVALID_MUTATION"
        result = {"execution": proposed} if proposed is not None else candidate
        pinned.parent.mkdir(exist_ok=True)
        PROBE.freeze(pinned, {"candidate": result, "status": status})
        return result


def seed(plan):
    ex = Executor(plan, "BASE")
    with PROBE.runner_lock(ex.journal / "runner.lock"):
        archive = prior_seed_cells(ex.cards, plan["service"])
        for uid, cell in archive.items():
            path, prior = ex.stored(SEED_HASH, uid)
            if prior is None:
                path.parent.mkdir(exist_ok=True)
                PROBE.freeze(path, cell)
            elif prior != cell:
                raise ValueError("archived seed cell differs")
        cohort = [c["uid"] for split in ("train", "frontier") for c in plan["splits"][split]]
        base = ex.execute(cohort, SEED, len(cohort))
        metrics = defaultdict(Counter)
        for row in base:
            card = ex.cards[row["uid"]]
            metrics[card["domain"]].update(assigned=1, both_scores=all(s is not None for s in row["scores"].values()))
        return {"counters": metrics, "new_requests_this_process": len(ex.ledger)}


def optimize(plan, mode):
    ex = Executor(plan, mode)
    base = Executor(plan, "BASE")
    ex.bind()
    cohort = {k: [card["uid"] for card in v] for k, v in plan["splits"].items()}
    baseline = {u: base.stored(SEED_HASH, u)[1] for k in ("train", "frontier") for u in cohort[k]}
    if any(r is None for r in baseline.values()):
        raise ValueError("settle the common native baseline before search")
    adapter = Adapter(ex, baseline)
    pin = ex.out / "GEPA_RESULT.json"
    if pin.exists():
        return READ(pin)
    with PROBE.runner_lock(ex.journal / "runner.lock"):
        result = gepa.optimize({"execution": SEED}, trainset=cohort["train"], valset=cohort["frontier"],
                               adapter=adapter, reflection_minibatch_size=6,
                               candidate_selection_strategy="pareto", sampling_strategy=IndependentSampling(3),
                               skip_perfect_score=False, max_metric_calls=EVAL_CAP,
                               stop_callbacks=MaxCandidateProposalsStopper(4),
                               run_dir=str(ex.out / "engine"), cache_evaluation=True,
                               display_progress_bar=False, raise_on_exception=True, seed=275)
        report = {"candidates": result.candidates, "frontier_scores": result.val_aggregate_scores,
                  "best_index": result.best_idx, "metrics": result.total_metric_calls,
                  "allocated_proposals": len(list((ex.out / "proposals").glob("*.json"))),
                  "physical_requests_this_process": len(ex.ledger)}
        PROBE.freeze(pin, report)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "seed", "trace", "score"))
    action = parser.parse_args().action
    plan = prepare()
    pin = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(pin, plan)
        result = {"sha256": sha(plan), "gepa": plan["version"], "caps": plan["caps"],
                  "allocation": {k: Counter(c["domain"] + "/" + c["stratum"] for c in rows)
                                 for k, rows in plan["splits"].items()},
                  "source_eligibility": plan["source_eligibility"],
                  "shortfalls": plan["shortfalls_by_cell"], "requests": 0}
    else:
        if READ(pin) != plan:
            raise ValueError("evolution manifest changed")
        result = seed(plan) if action == "seed" else optimize(plan, action.upper())
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
