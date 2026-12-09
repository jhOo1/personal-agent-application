"""Compare original and overflow-only QAMC with the author full-history endpoint."""

from argparse import ArgumentParser
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile

import tiktoken

from audit import runtime_core
from single_copy import single_copy_preparation


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from trial import MAX_STAGES, Serving, Transport, a, read_reference


GENERATION = ("original", "overflow-only")
ARMS = (*GENERATION, "author-full")
THRESHOLD = 32768


def candidates(research, formatter):
    known = a.exposure_roster(research)
    seen = set()
    encoder = tiktoken.get_encoding("cl100k_base")
    archive = research / a.HISTORICAL
    enrolled = []
    for directory in ("cupid_feedback_v1", "cupid_identifiability_v1"):
        for row in a.read(archive / directory / "INPUTS.json"):
            if directory == "cupid_feedback_v1":
                query, old = row["input"]["current_request"], row["input"]["prior_dialogues"]
                group = row["group"]
            else:
                query, old, group = row["query"], row["history"], a.group(row["persona_id"])
            if group not in known or group in seen:
                raise ValueError("Not an exact older development root")
            seen.add(group)
            sessions = [{"dialogue": session} for session in old]
            sources = a.serialize_sources(sessions, formatter)
            task = {"query": query, "current_context": "", "facts": []}
            state = runtime_core.initial_state(runtime_core.LANES)
            base = runtime_core.generalist_request(task, sources, state, 1, len(state))
            compact = single_copy_preparation(base)
            count = lambda wire: len(encoder.encode(a.encode(wire["messages"]).decode()))
            enrolled.append(dict(uid=row["uid"], cohort=directory, task=task, sources=sources,
                                 author_log=formatter(sessions), estimate=count(base),
                                 compact_estimate=count(compact)))
    salvage = [row for row in enrolled if row["compact_estimate"] <= THRESHOLD < row["estimate"]]
    control = max((row for row in enrolled if row["estimate"] <= THRESHOLD),
                  key=lambda row: (row["estimate"], a.digest(row["uid"])))
    if len(enrolled) != 16 or len(salvage) != 3:
        raise ValueError("Unexpected archived capacity roster")
    return {row["uid"]: row for row in [*salvage, control]}


def native_references(research, cases):
    archive = research / a.HISTORICAL
    references = {}
    for directory in {c["cohort"] for c in cases.values()}:
        data = a.read(archive / directory / "EVALUATION_ONLY.json")
        if directory == "cupid_feedback_v1":
            data = [dict(uid=r["uid"], preference=r["reference"]["current_contextual_preference"],
                         checklist=r["reference"]["current_checklist"]) for r in data]
        else:
            data = data["references"]
        for row in data:
            if row["uid"] in cases:
                references[row["uid"]] = dict(preference=row["preference"], checklist=row["checklist"])
    if references.keys() != cases.keys():
        raise ValueError("Expected references for every frozen older input")
    return references


class CapacityServing(Serving):
    def __init__(self, case, arm):
        self.stderr = TemporaryFile(mode="w+t", encoding="utf-8")
        self.proc = subprocess.Popen([sys.executable, "-B", str(HERE / "overflow_entry.py"), arm],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.stderr, text=True)
        self.stages = []
        self.last_writer = None
        self.writer_reply = None
        self.tell({"task": case["task"], "sources": case["sources"]})


def generate(transport, cases, generator):
    author_jobs = {(uid, "author-full"): a.wire(a.GENERATOR, generator["system_prompt"],
                    generator["user_prompt"].format(curr_request=case["task"]["query"],
                                                    interaction_log=case["author_log"]))
                   for uid, case in cases.items()}
    services = {(uid, arm): CapacityServing(case, arm)
                for uid, case in cases.items() for arm in GENERATION}
    outputs, trace = {}, {}
    try:
        for step in range(MAX_STAGES + 1):
            pending = {}
            for key, service in services.items():
                if key in outputs:
                    continue
                result, call = service.event()
                if call is None:
                    outputs[key] = result
                else:
                    pending[key] = call
            if step == MAX_STAGES and pending:
                raise ValueError("Unexpected extra model step")
            jobs = {key: request for key, (_, request) in pending.items()}
            if step == 0:
                jobs.update(author_jobs)
            if not jobs:
                break
            replies = transport.stage(f"Generate{step:02d}", jobs)
            if step == 0:
                outputs.update({key: replies[key] for key in author_jobs})
            for key, (stage, request) in pending.items():
                services[key].deliver(stage, request, replies[key])
    finally:
        for service in services.values():
            service.close()
    for key, service in services.items():
        trace[key] = dict(stages=service.stages,
                          writer=a.digest(service.last_writer) if service.last_writer else None)
    return outputs, trace


def execute(root, research, cases, generator, judge):
    transport = Transport(root / "transport")
    try:
        outputs, traces = generate(transport, cases, generator)
        a.immutable(root / "GENERATION.json", [[*key, value] for key, value in sorted(outputs.items())])
        refs = native_references(research, cases)
        jobs = {}
        for (uid, arm), result in outputs.items():
            if result["status"] != "OK":
                continue
            ref = refs[uid]
            jobs[uid, arm] = a.wire(a.JUDGE, judge["system_prompt"].format(
                preference=ref["preference"], checklist="\n".join(f"- {r}" for r in ref["checklist"])),
                judge["user_prompt"].format(user_request=cases[uid]["task"]["query"],
                                            ai_response=result["answer"]))
        grades = transport.stage("NativeGrade", jobs)
    finally:
        transport.close()

    rows = []
    for uid, case in cases.items():
        result = {}
        for arm in ARMS:
            key = uid, arm
            output = outputs[key]
            receipt = grades.get(key)
            score = a.native_grade(receipt["answer"]) if receipt and receipt["status"] == "OK" else None
            result[arm] = dict(generation=output["status"], recovered=output.get("recovered_preparations", 0),
                               native_score=score, **traces.get(key, {}))
        original, compact = [outputs[uid, arm] for arm in GENERATION]
        rows.append(dict(estimated_overflow=case["estimate"] > THRESHOLD, arms=result,
                         same_answer=original.get("answer") == compact.get("answer")
                         if original["status"] == compact["status"] == "OK" else None))
    receipts = [a.read(f) for f in (root / "transport").glob("*/visible/*/record.json")]
    counts = Counter(row["status"] for row in receipts)
    ledger = dict(physical=sum(counts.values()), statuses=dict(counts),
                  usage_unknown=sum(not row.get("usage") for row in receipts),
                  reported_tokens=sum((row.get("usage") or {}).get("total_tokens", 0) for row in receipts))
    a.immutable(root / "RESULT.json", dict(rows=rows, ledger=ledger))
    print(json.dumps(dict(rows=len(rows), ledger=ledger)), flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "run"))
    for argument in ("root", "research", "author"):
        parser.add_argument(f"--{argument}", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    if any((part / ".git").exists() for part in (root, *root.parents)):
        parser.error("Private records cannot go in a Git checkout")
    os.umask(0o077)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.stat().st_mode & 0o077:
        parser.error("Private output is accessible to other users")
    if args.phase == "run" and not (root / "FROZEN.json").is_file():
        parser.error("Freeze the cohort before running")
    with (root / "LOCK").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        a.check_runtime(a.HERE.parents[4])
        generator, judge, formatter = a.author_assets(args.author)
        cases = candidates(args.research, formatter)
        code = {name: a.digest((HERE / name).read_text()) for name in (
                "overflow_entry.py", "overflow_trial.py", "single_copy.py", "OVERFLOW_PROTOCOL.md")}
        pin = dict(service=read_reference()[1], code=code, cases={uid: a.digest(c) for uid, c in cases.items()})
        a.immutable(root / "FROZEN.json", pin)
        print(json.dumps(dict(tasks=len(cases), estimated_overflow=sum(
            c["estimate"] > THRESHOLD for c in cases.values()), registration=a.digest(pin))), flush=True)
        if args.phase == "run" and not (root / "RESULT.json").exists():
            execute(root, args.research, cases, generator, judge)


if __name__ == "__main__":
    main()
