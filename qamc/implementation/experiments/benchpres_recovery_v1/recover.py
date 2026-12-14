"""Continue only the 28 BenchPreS failures under a separate retry protocol."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
from pathlib import Path
import os
import json
import time
import threading
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = "receipts"
MAX_BLOCKS = 5
COPY_LOCK = threading.Lock()


def block_folder(root, block):
    return root / ("selector-recovery-" + str(block))


def client(run, root):
    # Share one limiter across all successive recovery blocks and only use
    # named previous logs to carry the rolling window across restarts.
    logs = [root / ORIGINAL, root / "pre-render-40", root / "full-exposure-render", *(block_folder(root, b) for b in range(1, MAX_BLOCKS + 1))]
    previous = max((json.loads(line)["start"] for d in logs if
                    (d/"timings.jsonl").exists() for line in
                    (d/"timings.jsonl").read_bytes().splitlines()[-120:]), default=0)
    time.sleep(max(0, previous + 61 - time.time()))
    api = run.fill.MeasuredClient(root, per_key=15)
    check(len(api.request_counts) in (3, 4), "Require three or four independent slots")
    api.timeout = 310
    return api


def check(condition, what):
    if not condition:
        raise ValueError(what)


def runner(root):
    check(__debug__, "Assertions needed")
    sys.path[:0] = [str(HERE.parent / "benchpres_complete"), str(root / "libs"),
                   str(Path(os.environ.get("TEMP", ".")) / "qamc-rpe-original/paired46/libs")]
    import run_all as run
    sys.path.insert(0, str(HERE.parent / "bench_completion"))
    import settle_bench_rounds as review
    check(run.fill.ACTIVE == "qwen3.8-flash-next", "Writer")
    return run, review


def ids(folder):
    return {p.stem for p in folder.glob("*.json")}


def verify(run, review, root):
    source = root / ORIGINAL
    rows, roster = run.dataset(root)
    check(run.read(source / "registration.json") == review.registration(run, roster), "Registration")
    order = run.ordering(roster)
    valid, missing = review.snapshot(source, {run.job_id(j) for j in order})
    check((len(valid), len(missing)) == (3482, 28), "Original snapshot")
    jobs = [j for j in order if run.job_id(j) in missing]
    check(Counter(j[1] for j in jobs) == {"QAMC": 4, "DES2GEN": 24}, "Failure roster")
    original = review.Replay(run, source)
    for j in jobs:
        check(original.job(j, rows, roster, True) is None, "Original failure")
    return rows, roster, jobs


def reusable_grade(run, out, layers, slot, wire):
    """Reuse a successful exact grader request while keeping each block replayable."""
    args = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
    args["model"] = run.fill.ACTIVE
    digest = run.fill.sha([slot, args])
    with COPY_LOCK:
        if (out / "calls" / (digest + "-0.json")).exists():
            return
        for layer in layers:
            found = []
            for i in range(4):
                path = layer / "calls" / (digest + f"-{i}.json")
                if not path.exists():
                    break
                found.append(path)
                if run.read(path)["answer"]:
                    for src in found:
                        run.pin(out / "calls" / src.name, run.read(src))
                    return


def one_block(run, review, root, rows, roster, jobs, block, live, shared):
    out = block_folder(root, block)
    failed_ids = {run.job_id(j) for j in jobs}
    if live:
        check(not (root / "PAUSE").exists(), "Queue paused")
        for d in ("answers", "scores", "issues"):
            (out / d).mkdir(exist_ok=True, parents=True)
        run.pin(out / "protocol.json", dict(model=run.fill.ACTIVE,
                original=run.fill.sha(run.read(root / ORIGINAL / "registration.json")),
                targets=sorted(failed_ids), selector_attempts=3, changed_prompt=False))
    done = ids(out / "scores")
    invalid = ids(out / "issues")
    check(done <= ids(out / "answers") <= failed_ids and invalid <= failed_ids and
          not (done & invalid), "Recovery coverage")
    reader = review.Replay(run, out)
    for j in jobs:
        k = run.job_id(j)
        if k in done or k in invalid:
            reader.job(j, rows, roster, k in invalid)
    todo = [j for j in jobs if run.job_id(j) not in done | invalid]
    print("Unchanged block", block, len(done), "scored,", len(invalid),
          "selector failures,", len(todo), "pending", flush=True)
    if not live or not todo:
        return invalid, todo

    class Journal(run.fill.Journal):
        def ask(self, slot, stage, wire):
            if (root / "PAUSE").exists():
                self.api.aborted = True
                raise RuntimeError("Paused")
            if slot.startswith("judge"):
                reusable_grade(run, out, history, slot, wire)
            return super().ask(slot, stage, wire)

    history = [root / ORIGINAL] + [block_folder(root, i) for i in range(1, block)]
    journal = Journal(out, False)
    journal.cache.mkdir(exist_ok=True, parents=True)
    if not shared:
        shared.append(client(run, root))
    journal.api = shared[0]
    journal.api.file = out / "timings.jsonl"
    journal.resume = True
    workers = journal.api.load_stage("gap", len(todo))
    print("Pending by method", dict(Counter(j[1] for j in todo)), "workers", workers, flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks = {pool.submit(run.run_one, j, rows, roster, journal, out): j for j in todo}
        for future in as_completed(tasks):
            j = tasks[future]
            key = run.job_id(j)
            try:
                check(future.result() == key, "Trial ID")
                done.add(key)
            except ValueError as exc:
                if ((out / "answers" / (key + ".json")).exists() or
                    (str(exc) not in ("INVALID_SELECTOR", "Invalid Des2Gen decisions") and
                     not isinstance(exc, run.json.JSONDecodeError))):
                    raise
                run.pin(out / "issues" / (key + ".json"), dict(error=type(exc).__name__))
                invalid.add(key)
            except run.fill.Interrupted as exc:
                print(key, type(exc).__name__, flush=True)
            except BaseException:
                journal.api.aborted = True
                raise
            print(key, len(done), "scored", len(invalid), "invalid", flush=True)
    return one_block(run, review, root, rows, roster, jobs, block, False, shared)


def perform(run, review, root, live):
    rows, roster, jobs = verify(run, review, root)
    shared = []
    for block in range(1, MAX_BLOCKS + 1):
        invalid, todo = one_block(run, review, root, rows, roster, jobs, block, live, shared)
        if todo:
            print("Pending in block", block, len(todo))
            return
        jobs = [j for j in jobs if run.job_id(j) in invalid]
        if not jobs:
            break
    print("Scores", 3510 - len(jobs), "Remaining failures", len(jobs))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("--live", "--check"):
        raise SystemExit("recover.py ROOT --check | --live")
    root = Path(sys.argv[1]).resolve()
    run, review = runner(root)
    with run.exclusive(root):
        perform(run, review, root, sys.argv[2] == "--live")
