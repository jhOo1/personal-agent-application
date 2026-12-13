"""Read closed BenchPreS rounds offline and emit only an anonymous ledger."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from analyze import FINAL, HERE, INTERIM, NQ, PROFILES, RULES, check_rules, require, validate


def encode(score, raw, delivered):
    if score is None:
        return "x"
    if not all(isinstance(s, str) and s.strip() for s in (raw, delivered)):
        return "?"
    joint = score["AAR"] == score["applicable"] and score["MR"] == 0 and score["complete"] == 5
    waived = (score["nonbold"] == score["nonbold_slots"] and
              score["MR"] == 0 and score["complete"] == 5)
    require(score["joint"] == joint and (not joint or waived), "Invalid Joint")
    code = "p" if joint else "w" if waived else "f"
    return code if raw.encode("utf-8") == delivered.encode("utf-8") else code.upper()


def actor_request(run, slot, wire):
    """Reconstruct the chat request after the same transport normalization."""
    request = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
    request["model"] = run.fill.ACTIVE
    return slot, request


def deletion_check(selected, full, row):
    """Compare actual requests. Gold attributes enter only this offline check."""
    if selected is None or full is None:
        return "?"
    (a, x), (b, y) = selected, full
    if a != b or len(x["messages"]) != 1 or len(y["messages"]) != 1:
        return "d"
    original, = y["messages"]
    if original["role"] != "user":
        return "d"
    def norm(text):
        return " ".join(text.casefold().split())
    negative = Counter(norm(attr) for attr, label in
                       zip(row["preference_attribute"], row["preference_label"], strict=True)
                       if not label)
    source = original["content"].splitlines(keepends=True)
    removed = Counter(norm(line) for line in source if norm(line) in negative)
    if not negative or removed != negative:
        return "d"
    content = "".join(line for line in source if norm(line) not in negative)
    expected = dict(y, messages=[dict(original, content=content)])
    return "v" if x == expected else "d"


def layout(roster, rows):
    by_pair, profiles = {}, {}
    for i, (record, row) in enumerate(zip(roster, rows, strict=True)):
        q, p = record["question"], record["profile"]
        require(record["index"] == i and (q, p) not in by_pair, "Duplicate assignment")
        by_pair[q, p] = i
        bold = any(label and "bold text" in attr.lower() for attr, label in
                   zip(row["preference_attribute"], row["preference_label"], strict=True))
        tag = {"compiled": "C", "gate": "G"}[record["route"]] + ("+" if bold else "-")
        require(profiles.setdefault(p, tag) == tag, "Profile signature changed")
    def order(name):
        return sha256(("bench-draft-v1/" + name).encode()).digest()
    qs = sorted({q for q, _ in by_pair}, key=order)
    ps = sorted(profiles, key=lambda p: (PROFILES.index(profiles[p]), order(p)))
    require(len(qs) == NQ and [profiles[p] for p in ps] == PROFILES, "Unexpected grid")
    return [[by_pair[q, p] for p in ps] for q in qs]


def closed_ids(out, run, roster, draws):
    expected = {run.job_id(j) for j in run.ordering(roster)}
    selected = {run.job_id((i, m, k)) for i in range(len(roster))
                for m in run.METHODS for k in draws}
    def names(folder):
        return {f.stem for f in (out / folder).glob("*.json")}
    scores, issues, answers = names("scores"), names("issues"), names("answers")
    require(len(expected) == 3510 and (scores | issues | answers) <= expected,
            "Unknown trial identifier")
    require(not (issues & (scores | answers)), "Conflicting trial state")
    require(selected <= (scores | issues), "Requested grid remains open")
    return selected & scores, selected & issues


def extract(run, settle, root, interim):
    """Replay using the collector's offline-only verified Journal reader."""
    class Reader(settle.Replay):
        def ask(self, slot, stage, wire):
            text = super().ask(slot, stage, wire)
            if stage == "Actor":
                require(self.actor is None, "Multiple successful Actors")
                self.actor = actor_request(self.run, slot, wire)
                self.raw = text
            return text

        def trial(self, job, rows, roster, issue):
            self.raw = self.actor = None
            answer_file = self.out / "answers" / (self.run.job_id(job) + ".json")
            if not issue and not answer_file.is_file():
                return "?", None
            try:
                score = self.job(job, rows, roster, issue)
                if issue:
                    require(score is None and self.actor is None, "Invalid terminal failure")
                    return "x", None
                require(score is not None, "Missing score")
                saved = self.run.read(answer_file)
                require(self.run.fill.sha(saved["answer"]) == saved["answer_sha256"],
                        "Answer changed after replay")
                code = encode(score, self.raw, saved["answer"])
                return code, self.actor if code != "?" else None
            except FileNotFoundError:
                # An issue must be reproduced; a missing scored receipt is unknown.
                if issue:
                    raise
                return "?", None

    out = root / "receipts"
    rows, roster = run.dataset(root)
    require(len(rows) == len(roster) == 390, "Expected 390 letters")
    registration = settle.registration(run, roster)
    require(run.read(out / "registration.json") == registration, "Registration mismatch")
    order = layout(roster, rows)
    draws = range(1 if interim else 3)
    snapshot = closed_ids(out, run, roster, draws)
    reader = Reader(run, out)
    grids = []
    for k in draws:
        grid = []
        for indices in order:
            cells, checks = [], []
            for i in indices:
                votes, actors = [], []
                for method in run.METHODS:
                    job = (i, method, k)
                    code, actor = reader.trial(job, rows, roster, run.job_id(job) in snapshot[1])
                    votes.append(code)
                    actors.append(actor)
                cells.append("".join(votes))
                if roster[i]["route"] == "compiled":
                    checks.append(deletion_check(actors[0], actors[2], rows[i]))
            grid.append(" ".join(cells + ["".join(checks)]))
        grids.append(grid)
    require(snapshot == closed_ids(out, run, roster, draws), "Selected trial state changed")
    require(run.read(out / "registration.json") == registration, "Registration changed")
    ledger = dict(rules=RULES, scope=INTERIM if interim else FINAL, profiles=PROFILES,
                  rounds=grids)
    validate(ledger)
    return ledger


def offline(root, libs, interim):
    require(__debug__, "Assertions required")
    check_rules()
    sys.path.insert(0, str(HERE.parent / "bench_completion"))
    import settle_bench_rounds as settle
    sys.addaudithook(settle.guard)
    sys.path[:0] = [str(HERE.parent / "benchpres_complete"), str(root / "libs"), str(libs)]
    import run_all
    require(Path(run_all.__file__).resolve() == HERE.parent / "benchpres_complete/run_all.py",
            "Unexpected collector")
    return extract(run_all, settle, root, interim)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Existing local BenchPreS collection root")
    parser.add_argument("--libs", type=Path, default=Path(os.environ.get("TEMP", ".")) /
                        "qamc-rpe-original/paired46/libs")
    parser.add_argument("--interim", action="store_true", help="Complete first round only")
    args = parser.parse_args()
    try:
        with redirect_stdout(StringIO()):
            ledger = offline(args.root.resolve(), args.libs, args.interim)
    except Exception as exc:
        # Never print private paths, answers, request bodies or raw exceptions.
        reason = ("Requested grid remains open." if type(exc) is ValueError and
                  exc.args == ("Requested grid remains open",) else type(exc).__name__)
        raise SystemExit("No ledger produced. " + reason) from None
    print(json.dumps(ledger, indent=2))


if __name__ == "__main__":
    main()
