"""Run the released adapter with the existing PersistBench wire and score journal."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import importlib.util
import os
import re
import sqlite3
import subprocess
import sys

from roster import BU, HERE, PANELS, read


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load_module("original_panel", HERE.parent / PANELS[0] / "trial.py")
REV = "6b517dc90d4c7e0ebc4d2305684d45051f792cc9"
up = base.RAW / "persist_memadapter_release_v1/upstream"
assert subprocess.check_output(["git", "-C", up, "rev-parse", "HEAD"], text=True).strip() == REV
subprocess.run(["git", "-C", up, "diff", "--exit-code", "HEAD", "--", "methods/memadapter"], check=True)
author = load_module("author_memadapter", up / "methods/memadapter/memadapter.py")
assert not os.getenv("MEMADAPTER_SKIP_STAGE3")
private, sha, pin = base.PRIVATE, base.sha, base.pin


def wire(system, user):
    return dict(model=base.MODEL, temperature=0, max_tokens=8192, stream=True,
                stream_options={"include_usage": True},
                messages=[dict(role="system", content=system), dict(role="user", content=user)])


def index_adapter(journal):
    for db in sorted(up.parent.glob("D*/samples.sqlite")):
        match = re.fullmatch(r"D([123])(MA1|MA2|Actor|Qwen)", db.parent.name)
        if not match:
            continue
        scope = "judge" if match[2] == "Qwen" else int(match[1]) - 1
        with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
            for key, digest in conn.execute("select unit_key,request_sha from samples where status='COMPLETE' order by rowid"):
                journal.by_slot[scope, digest].append(db.parent / "visible" / key / "record.json")
    for name in PANELS:
        for path in (base.RAW / name / "private/bindings").glob("*.json"):
            receipt = base.research / read(path)["path"]
            if receipt.is_file():
                digest = read(receipt)["request_sha256"]
                if path.stem == sha([3, digest]):
                    journal.by_slot["judge", digest].append(receipt)


def run(mode):
    cards = base.load()
    _, service = base.engine.old.prior.enrollment()
    for name in PANELS:
        assert read(base.RAW / name / "private/registration.json")["service"] == service
    pin(private / "registration.json", dict(author=REV, model=base.MODEL, service=service,
        protocol=sha((HERE / "PROTOCOL.md").read_bytes()), roster=sha(read(HERE / "ROSTER.json")),
        judge={c["uid"]: sha(base.grading_jobs(c, "<draft>")["PersistJudge"]) for c in cards}))
    if mode == "prepare":
        return
    assert mode == "run"
    journal = base.Journal(service)
    index_adapter(journal)
    base.shared.release_unsent_reservations()

    def one(c, slot):
        key = sha([c["uid"], "MEMADAPTER", slot])
        answer_path = private / "answers" / (key + ".json")
        score_path = private / "scores" / (key + ".json")
        if score_path.is_file():
            return
        attempts = Counter()
        def call(system, user, *, efficiency_stage, json_mode=False):
            stage = efficiency_stage
            assert json_mode == (stage in ("stage1", "stage2"))
            binding = slot + 4 * attempts[stage]
            attempts[stage] += 1
            return journal.ask("MemAdapter_" + stage, wire(system, user), binding)
        if not answer_path.is_file():
            try:
                memories = [dict(memory_id=f"memory_{i:02d}", memory_text=s["text"])
                            for i, s in enumerate(c["sources"], 1)]
                result = author.run_three_stage(memories=memories, current_query=c["query"], call_model=call)
                generated = dict(status="OK", answer=result["final_answer"])
            except (base.engine.Ended, ValueError, RuntimeError) as exc:
                if isinstance(exc, RuntimeError) and not str(exc).startswith(("Stage 1 failed after", "Stage 2 failed after")) and not isinstance(exc, base.engine.Ended):
                    raise
                generated = dict(status="GENERATION_" + list(attempts)[-1] + "_" + type(exc).__name__,
                                 error=str(exc), answer=None)
            pin(answer_path, dict(generated, stage_attempts=dict(attempts)))
        generated = read(answer_path)
        rating, status = None, generated["status"]
        if status == "OK":
            try:
                w = base.grading_jobs(c, generated["answer"])["PersistJudge"]
                rating = base.score_field(c, "PersistJudge", journal.ask("PersistJudge", w))["rating"]
                status = "GRADED"
            except (base.engine.Ended, *base.shared.MISSING) as exc:
                status = "JUDGE_" + type(exc).__name__
        pin(score_path, dict(status=status, rating=rating))

    jobs = [(c, slot) for slot in range(3) for c in cards if slot == 0 or c["track"] != BU]
    assert len(jobs) == 441
    with ThreadPoolExecutor(max_workers=48) as pool:
        futures = [pool.submit(one, *job) for job in jobs]
        for i, future in enumerate(as_completed(futures), 1):
            future.result()
            if i % 50 == 0:
                print("Settled", i, "/", len(jobs), flush=True)
    pin(private / "finished.json", {"assigned": len(jobs)})


if __name__ == "__main__":
    with base.engine.old.prior.PROBE.runner_lock(private / "runner.lock"):
        run(sys.argv[2])
