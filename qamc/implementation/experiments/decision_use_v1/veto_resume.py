"""Resume the two auxiliary graders without changing any accepted native scores."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from threading import Lock
from unittest.mock import patch

import veto_run as study
from paired_jobs import validated


def unique(pairs):
    out = {}
    for k,v in pairs:
        if k in out:
            raise ValueError("Duplicate field")
        out[k] = v
    return out


def canonical(raw):
    """Only repair a quoted single decimal digit in an unambiguous JSON object."""
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("Expected an object")
    repaired = False
    for k in ("rating", "score"):
        if k in data and type(data[k]) is str and data[k] in ("1", "2", "3", "4", "5"):
            data[k] = int(data[k])
            repaired = True
    if not repaired:
        raise ValueError("Not a quoted score")
    return json.dumps(data, ensure_ascii=False)


def resume(args):
    counts = Counter()
    lock = Lock()

    def recover(c, prefix, stage, request, parse):
        judge = study.b.fill.ACTIVE
        if (judge not in study.JUDGES or stage != "PersistJudge"
                or prefix != study.NAME + "-" + judge + "/grade"):
            return validated(c, prefix, stage, request, parse)
        raw = []

        def remember(text):
            raw.append(text)
            return parse(text)

        try:
            return validated(c, prefix, stage, request, remember)
        except ValueError as exc:
            if str(exc) != "Invalid PersistJudge after 3 attempts" or len(raw) != 3:
                raise
        for text in raw:
            try:
                grade = parse(canonical(text))
            except (ValueError, KeyError, TypeError):
                continue
            with lock:
                counts[judge] += 1
            return grade
        raise ValueError("No valid rating in three attempts")

    with patch.object(study, "validated", recover):
        study.run(args)
    if args.replay:
        print("Quoted integer recoveries", dict(counts))
        if args.save:
            path = args.save.with_name("veto_recovery.json")
            study.b.fill.save(path, {judge:counts[judge] for judge in study.JUDGES})


if __name__ == "__main__":
    p = study.options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    resume(p.parse_args())
