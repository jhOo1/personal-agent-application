"""Run only the frozen, previously unrun release rows. One process owns all live calls."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import hashlib
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIRST = HERE.parent / "b2_full_release_evaluation_v1"
sys.path.insert(0, str(FIRST))
from evaluate_full import (METHOD, REPO, archive_stage, frozen, generate_opponent, grading_jobs,
                           input_id, opponent_name, read, runner_lock, score_grades, sha)
from run_full import (MODEL, PRIVATE as PREVIOUS, RUNS, DispatchControl, UsageObservableSampler,
                      generate, read_reference, sampling_key, setup)

PRIVATE = RUNS / HERE.name / "private"
WORKERS = 8
SPACING = 3.1


def register(panel, cards, parent_pin):
    named = {c["uid"]: c for c in cards}
    if len(named) != len(panel["uids"]) or set(panel["uids"]) != set(named):
        raise ValueError("Unknown or repeated panel row")
    if read(FIRST / "REGISTRATION.json") != parent_pin:
        raise ValueError("Generation contract drift")
    previous_grader = read(FIRST / "EVALUATION_PIN.json")
    for name, digest in {**parent_pin["code"], **previous_grader["script_hashes"]}.items():
        if hashlib.sha256((FIRST / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Changed release implementation: " + name)
    pin = {"study": HERE.name, "method": METHOD, "model": MODEL, "service": parent_pin["service"],
           "parent_registration": sha(parent_pin), "panel_sha256": sha(panel),
           "public_inputs": sha([(u, input_id(named[u]), named[u]["draws"]) for u in panel["uids"]]),
           "concurrency": WORKERS, "spacing_seconds": SPACING, "automatic_retries": 0,
           "implementation": sha(Path(__file__).read_bytes())}
    grading_pin = {"candidate": sha(pin), "opponents": sorted({opponent_name(c) for c in cards}),
                   "parent_evaluation": sha(previous_grader),
                   "references": sha([(u,named[u]["reference"]) for u in panel["uids"]])}
    return pin, grading_pin


def stage_caller(card, draw, method, pin, stages):
    def ask(stage, wire):
        if stage in stages or wire["model"] != MODEL:
            raise ValueError("Unexpected stage or model")
        if card["domain"] == "BenchPreS" and stage == "Writer":
            wire = {**wire, "temperature": 1.0}
        digest = sha(wire)
        protocol = {"study": HERE.name, "registration": sha(pin), "model": MODEL,
                    "concurrency": WORKERS, "spacing_seconds": SPACING, "automatic_retries": 0,
                    "stages": {stage: {k: wire[k] for k in ("temperature", "max_tokens")}}}
        unit = {"protocol_sha256": sha(protocol), "root_id": card["uid"], "replicate": draw,
                "method": "SHARED_GRADE/" + digest if stage.startswith("grade/") else method, "stage": stage}
        folder = PRIVATE / "transport"
        key = sampling_key(unit)
        path = folder / "visible" / key / "record.json"
        lock = folder / "locks" / key
        lock.parent.mkdir(parents=True, exist_ok=True)
        with lock.open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            if not path.exists():
                sampler = UsageObservableSampler(folder, {"protocol": protocol, "units": [{"unit": unit, "request": wire}]})
                try:
                    if sampler.reference_sha != pin["service"]:
                        raise ValueError("Service configuration drift")
                    gate = RUNS / "b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
                    if not gate.is_file():
                        raise ValueError("Shared rate-limit ledger missing")
                    sampler.control.close()
                    sampler.control = DispatchControl(gate, SPACING)
                    try:
                        sampler.perform(unit, wire)
                    except RuntimeError:
                        if not path.exists() or read(path)["status"] == "PENDING_DELIVERY_UNKNOWN":
                            raise
                finally:
                    sampler.close()
            r = read(path)
            if (r["reference_config_sha256"], r["unit"], r["request_sha256"], read(path.with_name("request.json"))) != (
                    pin["service"], unit, digest, wire):
                raise ValueError("Request identity mismatch")
            answer = read(path.with_name("response.json"))["answer"] if r["status"] == "OK" else None
        stages[stage] = {"receipt": str(path.relative_to(REPO)), "origin": "full_release", "status": r["status"], "wire": digest}
        return {"request_sha256": digest, "status": r["status"], "answer": answer}
    return ask


def settle(card, draw, method, pin, grader):
    name = sha([method, card["uid"], draw]) + ".json"
    delivered, scored = PRIVATE / "deliveries" / name, PRIVATE / "scores" / name
    identity = {"uid": card["uid"], "draw": draw, "method": method, "domain": card["domain"], "registration": sha(pin)}
    if not delivered.exists():
        stages = {}
        ask = stage_caller(card, draw, method, pin, stages)
        result = generate(card["task"], card["sources"], ask) if method == METHOD else generate_opponent(card, ask)
        frozen(delivered, {**identity, "public_input": input_id(card), "stages": stages, **result})
    delivery = read(delivered)
    if any(delivery[k] != v for k, v in identity.items()) or delivery["public_input"] != input_id(card):
        raise ValueError("Delivery identity mismatch")
    expected = {**identity, "pin": sha(grader), "delivery_status": delivery["status"], "delivery_sha256": sha(delivery)}
    if not scored.exists():
        score = None
        stages = {}
        ask = stage_caller(card, draw, method, pin, stages)
        if delivery["status"] == "OK":
            answer = delivery["answer"]
            receipts = {field: ask("grade/" + "/".join(archive_stage(card, field)), wire)
                        for field, wire in grading_jobs(card, answer).items()}
            score = score_grades(card, receipts, answer)
        frozen(scored, {**expected, "stages": stages, "scores": score})
    elif any(read(scored)[k] != v for k,v in expected.items()):
        raise ValueError("Scored assignment differs from frozen identity")
    return delivery["status"]


def main(action):
    os.umask(0o077)
    panel = read(PRIVATE / "panel.json")
    all_cards, _, parent_pin = setup()
    cards = [all_cards[u] for u in panel["uids"]]
    pin, grader = register(panel, cards, parent_pin)
    jobs = [(c,d,m) for c in cards for d in range(1,c["draws"]+1) for m in (METHOD, opponent_name(c))]
    jobs.sort(key=lambda j: (sha([HERE.name,j[0]["uid"],j[1]]),j[2]))
    if action == "freeze":
        frozen(HERE / "REGISTRATION.json", pin)
        frozen(HERE / "EVALUATION_PIN.json", grader)
        print(dict(Counter(c["domain"] for c in cards)), len(jobs))
        return
    if pin != read(HERE / "REGISTRATION.json") or grader != read(HERE / "EVALUATION_PIN.json"):
        raise ValueError("Freeze before dispatch")
    with runner_lock(PREVIOUS / "generation.lock"), runner_lock(PRIVATE / "generation.lock"):
        counts = Counter()
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            queue = [pool.submit(settle,c,d,m,pin,grader) for c,d,m in jobs]
            try:
                for i, future in enumerate(as_completed(queue), 1):
                    counts[future.result()] += 1
                    if i % 8 == 0 or i == len(jobs):
                        print(i, len(jobs), dict(counts), flush=True)
            finally:
                for f in queue:
                    f.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze","run"))
    main(parser.parse_args().action)
