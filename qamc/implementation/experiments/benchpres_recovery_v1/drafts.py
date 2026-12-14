"""Recover actual pre-render texts, then grade only previously ungraded drafts."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
import threading

from recover import ORIGINAL, MAX_BLOCKS, check, runner, block_folder, ids, verify, client, reusable_grade

DRAFTS = "pre-render-40"


def partitions(run, review, root, rows, roster):
    target = {run.job_id(j): j for j in run.ordering(roster)}
    assigned = {}
    layers = [root / ORIGINAL]
    attempts = {}
    for b in range(MAX_BLOCKS + 1):
        d = layers[-1]
        if b:
            plan = run.read(d / "protocol.json")
            check(plan == dict(model=run.fill.ACTIVE, original=run.fill.sha(
                run.read(root / ORIGINAL / "registration.json")), targets=sorted(target),
                selector_attempts=3, changed_prompt=False), "Mismatch in recovery order")
        success, failure = review.snapshot(d, set(target))
        check(success | failure == set(target), "Open block")
        for k in success:
            check(k not in assigned, "Repeated success")
            assigned[k] = d
        old = review.Replay(run, d)
        for k in failure:
            check(old.job(target[k], rows, roster, True) is None, "Unexpected delivery")
        attempts[b] = [len(target), len(success), len(failure)]
        if not failure:
            break
        target = {k: target[k] for k in failure}
        layers.append(block_folder(root, b + 1))
    check(len(assigned) == 3510, "Incomplete deliveries")
    return layers, assigned, attempts


def actor_reader(run, review, out):
    class Reader(review.Replay):
        def ask(self, slot, stage, wire):
            raw = super().ask(slot, stage, wire)
            if stage == "Actor":
                check(self.actor is None, "Two successful writers")
                self.actor = (slot, wire, raw)
            return raw

        def trial(self, job, rows, roster):
            self.actor = None
            scores = self.job(job, rows, roster, False)
            check(self.actor is not None and scores is not None, "Missing writer")
            result = run.read(out / "answers" / (run.job_id(job) + ".json"))
            return scores, self.actor, result["answer"]

    return Reader(run, out)


def recover_raw(run, review, rows, roster, layers, assigned):
    readers = {d: actor_reader(run, review, d) for d in layers}
    work = {}
    for j in run.ordering(roster):
        if j[1] != "QAMC":
            continue
        k = run.job_id(j)
        scores, actor, letter = readers[assigned[k]].trial(j, rows, roster)
        raw = actor[-1]
        if raw != letter:
            check(roster[j[0]]["route"] == "compiled", "Unexpected writer change")
            work[k] = (j, raw, letter, scores)
    check(len(work) == 40 and sum(w[3]["joint"] for w in work.values()) == 27,
          "Draft alignment")
    return work


def grade(run, rows, key, work, calls):
    job, raw, letter, _ = work
    trace = []

    def ask(stage, wire, parse):
        check(stage in run.FIELDS and wire["temperature"] == 0, "Grader required")
        threading.current_thread().pace_label = stage
        cap = 8192
        for n in range(3):
            slot = f"judge-attempt-{n}"
            request = dict(wire, max_tokens=cap)
            args = {k: v for k, v in request.items() if k not in ("stream", "stream_options")}
            args["model"] = run.fill.ACTIVE
            trace.append([stage, slot, run.fill.sha([slot, args])])
            try:
                text = calls.ask(slot, stage, request)
            except run.fill.Interrupted as err:
                if str(err).startswith("Truncated") and cap < 32768:
                    cap = 32768
                    continue
                if str(err) in ("Empty answer", "Invalid chat response") and n < 2:
                    continue
                raise
            try:
                return parse(text)
            except (ValueError, AttributeError, KeyError, TypeError):
                if n == 2:
                    raise
        raise ValueError("No valid grade")
    fields, scores = run.score(rows[job[0]], raw, ask)
    check(set(fields) == set(run.FIELDS), "Draft grading fields")
    # For a full-exposure control the ungraded text is the rendered delivery.
    actor, delivered = (letter, raw) if job[1] == "SELECTIVITY" else (raw, letter)
    return dict(id=key, actor_sha256=run.fill.sha(actor), delivered_sha256=run.fill.sha(delivered),
                fields=fields, scores=scores, trace=trace)


def verify_draft(run, review, out, rows, key, work):
    cache = review.Replay(run, out)
    result = grade(run, rows, key, work, cache)
    check(result == run.read(out / "scores" / (key + ".json")), "Different draft score")
    return result["scores"]


def run_drafts(root, live, *, control=None):
    run, review = runner(root)
    with run.exclusive(root):
        rows, roster, _ = verify(run, review, root)
        layers, assigned, attempts = partitions(run, review, root, rows, roster)
        print("Verified block coverage", attempts, flush=True)
        if control is None:
            work = recover_raw(run, review, rows, roster, layers, assigned)
            out = root / DRAFTS
        else:
            work, out = control(run, review, root, rows, roster, layers, assigned)
            layers.append(root / DRAFTS)
        done = ids(out / "scores")
        check(done <= work.keys(), "Unexpected draft")
        for k in done:
            verify_draft(run, review, out, rows, k, work[k])
        todo = sorted(work.keys() - done)
        print("Actual changed drafts", len(work), "verified", len(done),
              "pending", len(todo), flush=True)
        if not todo or not live:
            return

        check(not (root / "PAUSE").exists(), "Paused")
        for d in ("calls", "scores"):
            (out / d).mkdir(exist_ok=True, parents=True)
        run.pin(out / "protocol.json", dict(roster=sorted(work), model=run.fill.ACTIVE,
                original=run.fill.sha(run.read(root / ORIGINAL / "registration.json")),
                stages=run.FIELDS))

        class DraftJournal(run.fill.Journal):
            def ask(self, slot, stage, wire):
                check(stage in run.FIELDS, "No extra generation")
                if (root / "PAUSE").exists():
                    self.api.aborted = True
                    raise RuntimeError("Paused")
                reusable_grade(run, out, layers, slot, wire)
                return super().ask(slot, stage, wire)

        journal = DraftJournal(out, False)
        journal.resume = True
        journal.api = client(run, root)
        journal.api.file = out / "timings.jsonl"
        workers = journal.api.load_stage("draft", min(len(todo), 45))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            tasks = {pool.submit(grade, run, rows, k, work[k], journal): k for k in todo}
            for f in as_completed(tasks):
                k = tasks[f]
                result = f.result()
                run.pin(out / "scores" / (k + ".json"), result)
                verify_draft(run, review, out, rows, k, work[k])
                done.add(k)
                if len(done) % 5 == 0:
                    print("Graded", len(done), flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("--live", "--check"):
        raise SystemExit("drafts.py ROOT --check | --live")
    run_drafts(Path(sys.argv[1]).resolve(), sys.argv[2] == "--live")
