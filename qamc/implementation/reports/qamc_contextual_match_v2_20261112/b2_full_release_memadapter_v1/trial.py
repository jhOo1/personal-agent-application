"""Second external RPEval method. The candidate is read exclusively from first-wave scores."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIRST = HERE.parent / "b2_full_release_evaluation_v1"
sys.path.insert(0, str(FIRST))
from evaluate_full import (METHOD, PRIVATE, REPO, archive_stage, client, frozen, grading_jobs,
                           opponent_name, read, runner_lock, score_grades, sha)
from full_opponents import public
from release_inputs import iter_release_cards
from qamc.contextual_match.memadapter_bridge import AUTHOR_COMMIT, MemAdapterBridge

ARM = "RELEASED_MEMADAPTER"
OUTPUT = PRIVATE.parents[1] / HERE.name / "private"
NAMES = ("MemInduction", "MemReflection", "MemGeneration")


@lru_cache(maxsize=1)
def adapter():
    return MemAdapterBridge(REPO / "literature/qamc_contextual_match_20261111/MemAdapter")


def generate(task, sources, ask):
    task = public(task, sources)
    prior = None
    for number, name in enumerate(NAMES, 1):
        tag = f"Stage{number}"
        wire = {**adapter().request(task, tag, prior), "max_tokens": 8192}
        reply = ask(name, wire)
        if reply["request_sha256"] != sha(wire):
            raise ValueError("Response does not belong to the author request")
        if reply["status"] != "OK":
            return reply["status"], None
        if number == 3:
            answer = reply["answer"].strip()
            return ("OK", answer) if answer else ("EMPTY_AUTHOR_DELIVERY", None)
        try:
            prior = adapter().parse(task, tag, reply["answer"])
        except (ValueError, TypeError, KeyError, AttributeError):
            return f"INVALID_STAGE{number}_CONTRACT", None


def prepare():
    cards = list(iter_release_cards("rpeval"))
    cache = read(PRIVATE / "supplemental_memadapter_receipts.json")
    coverage = read(FIRST / "MEMADAPTER_COVERAGE.json")
    first = read(FIRST / "REGISTRATION.json")
    grade = read(FIRST / "EVALUATION_PIN.json")
    if (coverage["release_pin"] != sha(first) or grade["candidate"] != sha(first)
            or coverage["private_index_sha256"] != sha(cache) or coverage["author_commit"] != AUTHOR_COMMIT
            or set(cache) != {c["uid"] for c in cards if c["development_uid"]}):
        raise ValueError("Prior coverage or attribution changed")
    registered = {"method": ARM, "author": adapter().manifest(), "model": first["model"],
                  "service": first["service"], "first_generation": sha(first), "first_evaluation": sha(grade),
                  "historical_assignment_index": sha(cache), "draw": 1, "release_rows": len(cards),
                  "inputs": sha([[c["uid"], sha([c["task"], c["sources"]]), sha(c["reference"])] for c in cards]),
                  "code": {str(p.relative_to(REPO)): sha(p.read_bytes()) for p in
                           (Path(__file__), HERE / "PROTOCOL.md", FIRST / "run_full.py", FIRST / "full_grading.py",
                            REPO / "src/qamc/contextual_match/memadapter_bridge.py")}}
    # The archived Stage1 observes memory only. Reuse this intermediate for a novel row
    # only if all historical assignments of that exact request identify a single attempt.
    paths = {}
    for item in cache.values():
        path = item["stages"]["MemInduction"]
        paths.setdefault(read(REPO / path)["request_sha256"], set()).add(path)
    partial = {}
    for c in cards:
        if c["uid"] not in cache:
            wire = adapter().request(public(c["task"], c["sources"]), "Stage1")
            donors = paths.get(sha(wire), set())
            if len(donors) == 1:
                path, = donors
                if read((REPO / path).with_name("request.json")) != wire:
                    raise ValueError("Induction donor differs from the release input")
                partial[c["uid"]] = {"MemInduction": path}
    registered["extra_induction_donors"] = len(partial)
    registered["partial_index"] = sha(partial)
    return cards, cache, partial, first, grade, registered


def primary_score(card, method, first, grade):
    name = sha([method, card["uid"], 1]) + ".json"
    score = read(PRIVATE / "scores" / name)
    delivery = read(PRIVATE / "deliveries" / name)
    if ((score["uid"], score["draw"], score["domain"], score["method"], score["registration"], score["pin"],
         score["delivery_sha256"]) != (card["uid"], 1, "RPEval", method, sha(first), sha(grade), sha(delivery))
            or delivery["public_input"] != sha([card["task"], card["sources"]])):
        raise ValueError("Unmatched first-wave assignment")
    return name, score


def evaluate(card, cache, partial, first, grade, pin, mode):
    uid = card["uid"]
    name, candidate = primary_score(card, METHOD, first, grade)
    target = OUTPUT / "scores" / name
    if target.exists():
        saved = read(target)
        if (saved["pin"], saved["uid"], saved["candidate_score"]) != (sha(pin), uid, sha(candidate)):
            raise ValueError("Existing result belongs to another assignment")
        if mode == "generate":
            return saved["status"]
    old = cache.get(uid)
    src = old["stages"] if old else partial.get(uid, {})
    ask, generation = client(card, 1, ARM, pin, src, mode)
    status, answer = generate(card["task"], card["sources"], ask)
    if old and (status != old["delivery_status"] or (set(src) & set(NAMES)) != set(generation)):
        raise ValueError("Archive did not replay the same execution path")
    delivery = {"uid": uid, "arm": ARM, "pin": sha(pin), "generation": generation, "status": status, "answer": answer}
    grades, bindings = None, {}
    if answer is not None:
        replies = {}
        for field, wire in grading_jobs(card, answer).items():
            stage = "grade/" + "/".join(archive_stage(card, field))
            history = {}
            if old:
                history[stage] = src[field]
            else:
                _, opponent = primary_score(card, opponent_name(card), first, grade)
                for prior in (candidate, opponent):
                    bound = prior["stages"].get(stage)
                    if bound and bound["wire"] == sha(wire):
                        history[stage] = bound["receipt"]
                        break
            grading, bound = client(card, 1, ARM, first, history, mode)
            replies[field] = grading(stage, wire)
            bindings.update(bound)
        grades = score_grades(card, replies, answer)
    result = {"uid": uid, "arm": ARM, "pin": sha(pin), "candidate_score": sha(candidate), "status": status,
              "delivery_sha256": sha(delivery), "stages": bindings, "scores": grades}
    frozen(OUTPUT / "deliveries" / name, delivery)
    frozen(target, result)
    return status


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "credit", "run"))
    args = cli.parse_args()
    os.umask(0o077)
    if args.action != "run":
        def offline(event, args):
            if event.startswith("socket."):
                raise RuntimeError("Offline mode")
        sys.addaudithook(offline)
    cards, cache, partial, first, grade, pin = prepare()
    if args.action == "freeze":
        frozen(HERE / "REGISTRATION.json", pin)
        print(len(cards), len(cache), len(partial))
        return
    if pin != read(HERE / "REGISTRATION.json"):
        raise ValueError("Registration changed")
    if args.action == "credit":
        # A separate output namespace contains only historical, immutable first draws.
        with runner_lock(OUTPUT / "supplement.lock"):
            counts = Counter(evaluate(c, cache, partial, first, grade, pin, "read")
                             for c in cards if c["uid"] in cache)
    else:
        # This wave requires a finished paired first wave and its sole live dispatch lock.
        # No primary candidate generator or comparator is reachable from this method.
        with runner_lock(PRIVATE / "generation.lock"), runner_lock(OUTPUT / "supplement.lock"):
            from full_panel_report import CANDIDATE, OPPONENTS
            for c in iter_release_cards():
                for arm in (CANDIDATE, OPPONENTS[c["domain"]]):
                    for draw in range(1, c["draws"] + 1):
                        if not (PRIVATE / "scores" / (sha([arm, c["uid"], draw]) + ".json")).is_file():
                            raise RuntimeError("First-wave assignment has not settled")
            with ThreadPoolExecutor(max_workers=6) as pool:
                counts = Counter(pool.map(lambda c: evaluate(c, cache, partial, first, grade, pin, "generate"), cards))
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    main()
