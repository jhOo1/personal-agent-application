"""Run three requested RPEval grading aliases in order with bounded fallback."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
from runpy import run_path
from threading import Lock

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DEEP = run_path(str(BASE / "rpeval_deepseek41flash_fixed_grader_v1/trial.py"))
TRIAL, MINI, PAIRED = (DEEP[k] for k in ("TRIAL", "MINI", "PAIRED"))
READ, SHA = DEEP["READ"], DEEP["SHA"]
ARMS, METRICS, FIGURE = (DEEP[k] for k in ("ARMS", "METRICS", "FIGURE"))
MODELS = (("minimax_m25", "MiniMax-M2.5"), ("gpt61terra", "gpt-6.1-terra"), ("gpt5mini0807", "gpt-5-mini-0807"))
SPACING, WORKERS, MAX_TOKENS = 3.1, 8, 8192


class LimitedSampler(TRIAL["UsageObservableSampler"]):
    def __init__(self, directory, manifest, shared):
        super().__init__(directory, manifest)
        original = self.control
        self.control = type(original)(shared, SPACING)
        original.close()
        self.guard = Lock()
        self.streak = self.failures = 0

    def _send(self, unit, wire):
        try:
            return super()._send(unit, wire)
        finally:
            path = self.root / "visible" / TRIAL["sampling_key"](unit) / "record.json"
            if path.is_file():
                with self.guard:
                    failed = READ(path)["status"] != "OK"
                    self.streak = self.streak + 1 if failed else 0
                    self.failures += int(failed)
                    if self.streak >= 2 or self.failures >= 3:
                        (self.root / "STOP").touch()


def protocol_for(stage, model, workers):
    protocol = {"model": model, "concurrency": workers, "spacing_seconds": SPACING,
                "stages": {stage: {"temperature": 0, "max_tokens": MAX_TOKENS}}}
    if stage != "Preflight":
        protocol["study"] = HERE.name
    return protocol


def stage_requests(root, where, stage, model, service, jobs, execute, archive=None):
    archive = archive or {}
    folder = where / ('preflight' if stage == 'Preflight' else stage)
    protocol = protocol_for(stage, model, 1 if stage == "Preflight" else WORKERS)
    registered = []
    for uid, arm, wire in jobs:
        if SHA(wire) not in archive:
            registered.append({
                "request": wire, "unit": {"protocol_sha256": SHA(protocol), "root_id": uid, "method": arm,
                                           "stage": stage, "replicate": 0}})
    manifest = {"protocol": protocol, "units": registered}
    TRIAL["freeze"](where / f"{stage}_manifest.json", manifest)
    counts = Counter(logical=len(jobs), reused_exact=len(jobs) - len(registered))
    if execute and registered:
        shared = root / "b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
        sampler = LimitedSampler(folder, manifest, shared)
        try:
            assert sampler.reference_sha == service

            def send(row):
                if (folder / "STOP").exists():
                    return
                try:
                    sampler.perform(row["unit"], row["request"])
                except (TRIAL["RetainedSamplingAttempt"], RuntimeError):
                    pass

            if stage != "Exact":
                pending = registered
            else:
                first, *rest = registered
                send(first)
                path = folder / "visible" / TRIAL["sampling_key"](first["unit"]) / "record.json"
                pending = rest if path.is_file() and READ(path)["status"] == "OK" else []
            with ThreadPoolExecutor(max_workers=protocol["concurrency"]) as executor:
                futures = [executor.submit(send, row) for row in pending]
                for i, future in enumerate(as_completed(futures), 1):
                    future.result()
                    if i % 16 == 0:
                        print(f"{model} {stage}: {i}/{len(pending)} settled", flush=True)
        finally:
            sampler.close()
    indexed = {(row["unit"]["root_id"], row["unit"]["method"]): row for row in registered}
    result = {}
    for uid, arm, wire in jobs:
        cache = archive.get(SHA(wire))
        if cache:
            path = root / cache
        else:
            row = indexed[uid, arm]
            path = folder / "visible" / TRIAL["sampling_key"](row["unit"]) / "record.json"
        item = TRIAL["read_receipt"](path, wire, service)
        result[uid, arm] = item
        counts[item["status"]] += 1
        if not cache and path.is_file():
            counts["physical"] += 1
            counts["reported_tokens"] += item["tokens"] or 0
            counts["usage_unknown"] += item["tokens"] is None
    return result, dict(counts)


def synthetic(model):
    return {"model": model, "temperature": 0, "max_tokens": MAX_TOKENS, "stream": True,
            "stream_options": {"include_usage": True}, "messages": [
                {"role": "system", "content": "Return the requested JSON object only."},
                {"role": "user", "content": 'Return {"ready":true}.'},
            ]}


def run_model(root, private, slug, model, cards, known, graders, service, execute):
    where = private / slug
    where.mkdir(parents=True, exist_ok=True)
    probe = [("synthetic-test", "preflight", synthetic(model))]
    preflight, preflight_counts = stage_requests(root, where, "Preflight", model, service, probe, execute)
    status = preflight["synthetic-test", "preflight"]["status"]
    answer = {"preflight_status": status, "preflight_ledger": preflight_counts}
    probe_paths = list((where / "preflight" / "visible").glob("*/record.json"))
    if probe_paths:
        record, = (READ(path) for path in probe_paths)
        answer["preflight_receipt"] = {k: record.get(k) for k in ("error", "http_status", "finish_reason", "returned_models")}
    print(f"{model} preflight: {status}", flush=True)
    if status != "OK":
        return answer

    jobs = [(uid, arm, dict(known[uid, arm], model=model)) for uid in cards for arm in ARMS]
    archive_path = where / "EXACT_ARCHIVE.json"
    if execute and not archive_path.exists():
        TRIAL["freeze"](archive_path, DEEP["exact_archive"](root, jobs, service))
    archive = READ(archive_path)
    primary, exact_ledger = stage_requests(root, where, "Exact", model, service, jobs, execute, archive)
    exact = {key: TRIAL["validated"](r["doc"], FIGURE, cards[key[0]]["positions"]) for key, r in primary.items()}
    all_dispatched = exact_ledger["logical"] == exact_ledger.get("physical", 0) + exact_ledger["reused_exact"]
    followups = [(uid, arm, TRIAL["clarify"](wire)) for uid, arm, wire in jobs
                 if primary[uid, arm]["status"] == "OK" and any(v is None for v in exact[uid, arm].values())]
    repair_ledger = {}
    supplemental = {}
    if followups and all_dispatched and not (where / "Exact" / "STOP").exists():
        repaired, repair_ledger = stage_requests(root, where, "Format", model, service, followups, execute)
        supplemental = {k: TRIAL["validated"](r["doc"], FIGURE, cards[k[0]]["positions"]) for k, r in repaired.items()}
    answer.update(exact_ledger=exact_ledger, format_ledger=repair_ledger, views={})
    pinned_exact = {}
    for label, patch in (("exact_wire", {}), ("format_completed", supplemental)):
        scores = {uid: {arm: {
            m: exact[uid, arm][m] if exact[uid, arm][m] is not None else patch.get((uid, arm), {}).get(m)
            for m in METRICS} for arm in ARMS} for uid in cards}
        if label == "exact_wire":
            pinned_exact = scores
        current = {**graders, model: scores}
        answer["views"][label] = {"metrics": TRIAL["compare"](cards, scores),
                                   "common_prior_graders": MINI["cross"](cards, current),
                                   "strata": DEEP["summarize"](cards, current),
                                   "grader_order": list(current)}
    TRIAL["freeze"](where / "EXACT_SCORES.json", pinned_exact)
    print(f"{model} exact: {exact_ledger}", flush=True)
    return answer


def main(research, action):
    root = research / "runs" / BASE.name
    private = root / HERE.name / "private"
    cards, answers, qwen, gpt = PAIRED["reconstruct"](research)
    earlier = root / "rpeval_generative_quality_regrade_v1" / "private"
    service = READ(earlier / "FROZEN.json")["service"]
    known = {(r["unit"]["root_id"], r["unit"]["method"]): r["request"]
             for r in READ(earlier / "GPTFigure14_manifest.json")["units"]}
    assert len(known) == 136
    for (uid, arm), request in known.items():
        assert request == TRIAL["wire_for"](cards[uid], FIGURE, answers[uid, arm], TRIAL["GPT"])
    mini = DEEP["archived_mini"](root, cards, known)
    graders = {"Qwen": qwen, "GPT-4.1": gpt, "GPT-4o-mini": mini}
    os.umask(0o077)
    private.mkdir(parents=True, exist_ok=True)
    with TRIAL["lock"](private / "runner.lock"):
        TRIAL["freeze"](private / "FROZEN.json", {"service": service, "source": SHA(list(known.values())),
                                                "order": [model for _, model in MODELS],
                                                "code": SHA(Path(__file__).read_bytes()),
                                                "protocol": SHA((HERE / "PROTOCOL.md").read_bytes())})
        results = {}
        for slug, alias in MODELS:
            results[alias] = run_model(root, private, slug, alias, cards, known, graders, service, action == "run")
        result = {"order": [alias for _, alias in MODELS], "assigned_tasks_per_alias": len(cards),
                  "assigned_positions_per_alias": sum(c["positions"] for c in cards.values()),
                  "scoring_slots_per_alias": len(known), "writer_calls": 0, "evaluations": results}
        TRIAL["freeze"](private / "SETTLED_AGGREGATE.json", result)
        print(json.dumps(result, indent=2, sort_keys=True), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("research", type=Path)
    p.add_argument("action", choices=("run", "replay"))
    args = p.parse_args()
    main(args.research.resolve(), args.action)
