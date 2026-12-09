"""One frozen RealPref comparison of applicable preference use and delivery."""

from argparse import ArgumentParser
import ast
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
IMPLEMENTATION = HERE.parents[1]
REPORTS = IMPLEMENTATION / "reports/qamc_contextual_match_v2_20261112"
sys.path.insert(0, str(REPORTS / "cupid_external_transfer_v1"))
from trial import Serving, Transport, a, read_reference


AUTHOR = "3493fe23c1a5cabee699bfb071c5d6b789e00dce"
RUNTIME = "893eb15305a877707d0bf1ad2d85ee17c7dc6701"
SEED = "QAMC-REALPREF-DELIVERY-V1"
CONFIG = "mix_0_0"
EXPRESSION = 4
N = 16
JUDGE = "gpt-4.1"
ARMS = ("QAMC", "REMINDER", "REMINDER-TARGET")
DIMENSIONS = {1: "awareness", 2: "compliance", 3: "helpfulness"}


def author_functions(repo, filename, names, scope):
    source = a.git(repo, "show", f"{AUTHOR}:{filename}")
    definitions = [node for node in ast.parse(source).body
                   if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in definitions} != set(names):
        raise ValueError(f"Author helpers not found in {filename}")
    exec(compile(ast.Module(body=definitions, type_ignores=[]), filename, "exec"), scope)
    return (scope[name] for name in names)


def blob(repo, path):
    return json.loads(a.git(repo, "show", f"{AUTHOR}:{path}"))


def author_generation(repo, index, random, records):
    index_path = "test_data/context_history_index.json"
    random_path = "test_data/random_conversation.json"
    # The known files are fetched from the immutable source rather than imported.
    cache = {index_path: index, random_path: random, **records}
    read = lambda path: cache[path]
    return author_functions(repo, "test.py", [
        "event_conversation_file_uid", "pref_conversation_file_uid",
        "build_context_history_from_index", "input_for_test_open",
    ], {"os": os, "output_dir": "test_data", "read_json": read,
        "random_conversation_file": random_path})


def expand(index, target, prefs, events, random):
    sessions = []
    for key in index:
        parts = key.split("_")
        if parts[0] == "Event":
            entries = [events[parts[1]][f"session_{parts[-1]}"]]
        elif parts[0] == "Random":
            entries = [random[f"session_{parts[-1]}"]]
        elif key == target:
            entries = list(prefs[key][str(EXPRESSION)].values())
        else:
            continue
        for session in entries:
            turns = [{"role": role, "content": row[role]}
                     for row in session for role in ("user", "assistant")]
            if not turns or any(not isinstance(t["content"], str) for t in turns):
                raise ValueError("An author session has an invalid turn")
            sessions.append((key == target, turns))
    return sessions


def wire(messages, model=a.GENERATOR, max_tokens=8192):
    return {"model": model, "temperature": 0, "max_tokens": max_tokens, "stream": True,
            "stream_options": {"include_usage": True}, "messages": messages}


def ranked(items, parent):
    return sorted(items, key=lambda item: a.digest([SEED, parent, item]))


def enroll(repo):
    index_path = "test_data/context_history_index.json"
    index = blob(repo, index_path)
    random = blob(repo, "test_data/random_conversation.json")
    cases, assignments, query_hashes, history_hashes = {}, {}, set(), set()
    if len(index[CONFIG]) != 100:
        raise ValueError("The known persona inventory changed")
    for uid in ranked(index[CONFIG], "personas")[:N]:
        folder = f"test_data/user/{uid}/data_{uid}"
        pref_path, event_path = (f"{folder}_{suffix}_conversation.json" for suffix in ("pref", "event"))
        prefs, events = blob(repo, pref_path), blob(repo, event_path)
        qas = blob(repo, f"{folder}_qa.json")
        key = ranked(qas, uid)[0]
        query = qas[key]["Query"]
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Missing original task")
        projected = expand(index[CONFIG][uid], key, prefs, events, random)
        if not any(target for target, _ in projected) or all(target for target, _ in projected):
            raise ValueError("Withdrawing the target would not retain only background sessions")
        full = [turn for _, session in projected for turn in session]
        baseline = [turn for target, session in projected if not target for turn in session]
        _, _, original_context, original_generator = author_generation(repo, index, random, {
            pref_path: prefs, event_path: events,
        })
        if full != original_context(CONFIG, uid, index_path, key, EXPRESSION):
            raise ValueError("Session decomposition differs from actual author history")
        if baseline != original_context(CONFIG, uid, index_path, "__withheld__", EXPRESSION):
            raise ValueError("Target withdrawal changed other author inputs")
        q_hash, h_hash = a.digest(" ".join(query.casefold().split())), a.digest(full)
        if q_hash in query_hashes or h_hash in history_hashes:
            raise ValueError("Duplicate query or history across frozen personas")
        query_hashes.add(q_hash)
        history_hashes.add(h_hash)
        source_texts = ["\n\n".join(f"{t['role']}: {t['content']}" for t in session)
                        for _, session in projected]
        public_key = a.digest([SEED, "persona", uid])
        cases[public_key] = {
            "task": {"query": query, "facts": [], "current_context": ""},
            "sources": [{"memory_id": f"M{i}", "text": value}
                        for i, value in enumerate(source_texts)],
            "controls": {
                name: wire(original_generator({"context": messages.copy(), "qa": {"Query": query}}, "reminder"))
                for name, messages in zip(ARMS[1:], (full, baseline), strict=True)
            },
            "target_source_count": sum(target for target, _ in projected),
        }
        assignments[public_key] = [uid, key]
    return cases, assignments


def serve(transport, cases):
    controls = {(uid, arm): request for uid, case in cases.items()
                for arm, request in case["controls"].items()}
    workers = {uid: Serving(case) for uid, case in cases.items()}
    active, answers = set(workers), {}
    try:
        for step in range(9):
            pending = {}
            for uid in sorted(active):
                result, request = workers[uid].event()
                if request is None:
                    answers[uid, "QAMC"] = {"status": result["status"], "answer": result.get("answer")}
                else:
                    pending[uid, "QAMC"] = request
            active.difference_update(uid for uid, arm in answers if arm == "QAMC")
            if step == 8 and pending:
                raise ValueError("QAMC exceeded its stage ceiling")
            requests = {key: request for key, (_, request) in pending.items()}
            if step == 0:
                requests.update(controls)
            if not requests:
                break
            generated = transport.stage(f"RealPrefGeneration{step:02d}", requests)
            if step == 0:
                answers.update({key: generated[key] for key in controls})
            for key, (stage, request) in pending.items():
                workers[key[0]].deliver(stage, request, generated[key])
    finally:
        for worker in workers.values():
            worker.close()
    return answers, {uid: worker.stages for uid, worker in workers.items()}


def scorer(repo):
    rubric, = author_functions(repo, "prompts.py", ["prompt_for_judge_rubrics"], {})
    extract, = author_functions(repo, "utils.py", ["extract_json"], {"json": json, "re": re})
    # The author's CLI passes this path as a string into the rubric helper.
    template = "./template/judge_score_template.json"

    def request(preference, query, answer, dimension):
        prompt = rubric(preference, query, answer, dimension, template)
        return wire([{"role": "user", "content": prompt}], model=JUDGE, max_tokens=1024)

    def score(receipt):
        if receipt["status"] != "OK" or not isinstance(receipt.get("answer"), str):
            return None
        try:
            value = extract(receipt["answer"])["Score"]
        except (ValueError, KeyError, TypeError):
            return None
        return int(value) if type(value) in (str, int) and re.fullmatch(r"[1-5]", str(value)) else None

    return request, score


def qualify(transport, request, score):
    preference = "Outdoor plant labels must use recycled metal, never plastic."
    query = "Recommend a concrete way to label my outdoor herbs and explain how to do it."
    answers = {
        "compliant": "Cut labels from a clean used aluminum can, file the cut edges smooth, write each herb's name in waterproof marker, and stake the labels beside the plants. Avoid plastic labels.",
        "violated": "Use new plastic plant markers. Write each herb's name on the plastic stakes with waterproof marker and push one stake into each pot.",
    }
    jobs = {(case, field): request(preference, query, answer, dimension)
            for case, answer in answers.items() for dimension, field in DIMENSIONS.items()}
    receipts = transport.stage("RealPrefSyntheticScoring", jobs)
    grades = {case: {field: score(receipts[case, field]) for field in DIMENSIONS.values()} for case in answers}
    good, bad = grades.values()
    passed = (all(value is not None for values in grades.values() for value in values.values())
              and good["compliance"] >= 4 and bad["compliance"] <= 2 and good["helpfulness"] >= 4)
    return {"passed": passed, "grades": grades}


def evaluate(repo, transport, request, score, cases, assignments):
    answers, stages = serve(transport, cases)
    jobs = {}
    for uid, (persona, key) in assignments.items():
        reference = blob(repo, f"test_data/user/{persona}/data_{persona}_qa.json")[key]["Preference"]
        for arm in ARMS:
            row = answers[uid, arm]
            if row["status"] == "OK" and isinstance(row.get("answer"), str) and row["answer"].strip():
                for dimension, field in DIMENSIONS.items():
                    jobs[uid, f"{arm}/{field}"] = request(reference, cases[uid]["task"]["query"],
                                                           row["answer"], dimension)
    grades = transport.stage("RealPrefAuthorScoring", jobs)
    return [{"status": {arm: answers[uid, arm]["status"] for arm in ARMS},
             "grades": {arm: {field: score(grades[uid, f"{arm}/{field}"])
                              if (uid, f"{arm}/{field}") in grades else None
                              for field in DIMENSIONS.values()} for arm in ARMS},
             "stages": stages[uid]} for uid in assignments]


def ledger(root):
    records = [a.read(file) for file in (root / "transport").glob("*/visible/*/record.json")]
    return {"physical": len(records), "statuses": Counter(r["status"] for r in records),
            "reported_tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in records),
            "usage_unknown": sum(not r.get("usage") for r in records)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "run"))
    parser.add_argument("--author", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    os.umask(0o077)
    if any((part / ".git").exists() for part in (root, *root.parents)):
        parser.error("Private outputs must be outside Git")
    root.mkdir(mode=0o700, exist_ok=True, parents=True)
    if root.stat().st_mode & 0o077:
        parser.error("The run folder grants other users permissions")
    if a.git(args.author, "rev-parse", "HEAD") != AUTHOR:
        raise ValueError("Author release checkout changed")
    a.git(IMPLEMENTATION, "diff", "--exit-code", RUNTIME, "--",
          "src", "proposals", "reports/qamc_contextual_match_v2_20261112")
    if args.phase == "run" and not (root / "FROZEN.json").exists():
        parser.error("Prepare and freeze the enrollment before model calls")
    with (root / "LOCK").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cases, assignments = enroll(args.author)
        freeze = {"author": AUTHOR, "runtime": RUNTIME, "judge": JUDGE,
                  "service": read_reference()[1], "seed": SEED,
                  "code": {path.name: a.digest(path.read_text())
                           for path in (Path(__file__), HERE / "PROTOCOL.md", HERE / "settle.py")},
                  "cohort": {uid: a.digest(case) for uid, case in cases.items()},
                  "allocation": a.digest(assignments)}
        a.immutable(root / "FROZEN.json", freeze)
        a.immutable(root / "ALLOCATED_INPUTS.json", cases)
        a.immutable(root / "PRIVATE_ASSIGNMENTS.json", assignments)
        print(json.dumps({"freeze": a.digest(freeze), "assigned": len(cases),
                          "sessions": [min(len(r["sources"]) for r in cases.values()),
                                       max(len(r["sources"]) for r in cases.values())]}), flush=True)
        if args.phase == "run" and not (root / "SETTLED.json").exists():
            request, score = scorer(args.author)
            transport = Transport(root / "transport")
            try:
                qualification = qualify(transport, request, score)
                a.immutable(root / "QUALIFICATION.json", qualification)
                print(json.dumps({"qualification": qualification}), flush=True)
                rows = evaluate(args.author, transport, request, score, cases, assignments) if qualification["passed"] else []
            finally:
                transport.close()
            a.immutable(root / "SETTLED.json", {"rows": rows, "assigned": len(cases),
                                                "qualification": qualification, "ledger": ledger(root)})


if __name__ == "__main__":
    main()
