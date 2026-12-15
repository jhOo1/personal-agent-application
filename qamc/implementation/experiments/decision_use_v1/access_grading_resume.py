"""Replay the locked study, allowing the existing single-digit repair only on exhaustion."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from threading import Lock
from unittest.mock import patch

import access_grading_run as study
from bound_grade_run import score as one
from confirmation_results import require


def resume(args):
    study.b.fill.bridges(args.root.resolve())
    records = study.prepare(args)
    counts = Counter()
    mutex = Lock()

    def score(c, phase, ref, texts):
        judge = study.b.fill.ACTIVE
        require(judge in study.JUDGES and phase.startswith(study.NAME + "-" + judge + "/"),
                "Unexpected grade")
        values = {}
        for k, text in texts.items():
            values[k], converted = one(c, phase + "/grade", ref, text)
            with mutex:
                counts[judge, "converted"] += int(converted)
                counts[judge, "all"] += 1
        return values

    with patch.object(study, "score", score):
        results = {m: study.grade(args, records, m) for m in study.JUDGES}
    if args.replay:
        audit = {m: dict(quoted=counts[m, "converted"], graded=counts[m, "all"]) for m in study.JUDGES}
        require(all(r["graded"] == 537 for r in audit.values()), "Missing distinct texts")
        print(audit)
        if args.save:
            study.b.fill.save(args.save.with_name("access_grading_recovery.json"), audit)
    if args.save and (args.live or args.replay):
        study.b.fill.save(args.save, dict(version=study.LOCK, judges=results))


if __name__ == "__main__":
    p = study.options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    resume(p.parse_args())
