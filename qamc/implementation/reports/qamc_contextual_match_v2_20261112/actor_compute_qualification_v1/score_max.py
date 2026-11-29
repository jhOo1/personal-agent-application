"""Score saved Max answers, reusing exact current-cohort Flash grades."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import qualify as q
import score_first_pairs as prior

OLD = prior.PRIVATE
RUN = q.RUN.with_name(q.RUN.name + "_max_quality")
PRIVATE = RUN / "private"


def prepare(asset):
    initial = prior.prepare(asset)
    assert initial[0] == q.read(OLD / "FREEZE.json")
    initial_grades = {tuple(row[:3]): row[-1] for row in q.read(OLD / "GRADES.json")}
    assert initial_grades.keys() == initial[1].keys()
    saved_by_wire = {}
    for key, result in initial_grades.items():
        digest = q.sha(initial[1][key])
        assert digest == result["request_sha256"]
        saved_by_wire[digest] = result

    report = q.report
    with patch.object(q, "report", lambda pin: dict(report(pin), qualified_effort=False)):
        prepared = prior.prepare(asset)
    assert prepared[4] == ("default", "max")
    identity, jobs, *_ = prepared
    saved = {key: saved_by_wire[q.sha(w)] for key, w in jobs.items() if q.sha(w) in saved_by_wire}
    assert all(key in saved for key in jobs if key[1] == "default")
    new = {key: w for key, w in jobs.items() if key not in saved}
    assert 0 < len(new) <= 20
    pin = dict(identity, experiment_sha256=q.sha({
        "base": identity, "first_freeze": initial[0],
        "saved": [[*key, r["request_sha256"]] for key, r in sorted(saved.items())],
        "new": [[*key, q.sha(wire)] for key, wire in sorted(new.items())],
        "code": q.sha(Path(__file__).read_bytes()),
        "protocol": q.sha((q.HERE / "MAX_QUALITY_PROTOCOL.md").read_bytes()),
    }))
    return pin, prepared, saved, new


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("freeze", "run", "report"))
    cli.add_argument("asset", type=Path)
    args = cli.parse_args()
    pin, prepared, saved, new = prepare(args.asset.read_bytes())
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args.action == "freeze":
        q.probe.freeze(PRIVATE / "FREEZE.json", pin)
        print(f"reusing {len(saved)} exact grades, {len(new)} new logical grades")
    else:
        assert q.read(PRIVATE / "FREEZE.json") == pin
        if args.action == "run":
            with patch.multiple(prior, RUN=RUN, PRIVATE=PRIVATE / "new"):
                prior.run((pin, new))
            fresh = {tuple(row[:3]): row[-1] for row in q.read(PRIVATE / "new" / "GRADES.json")}
            assert new.keys() == fresh.keys()
            q.probe.freeze(PRIVATE / "GRADES.json", [[*key, grade] for key, grade in (saved | fresh).items()])
        else:
            with patch.multiple(prior, RUN=RUN, PRIVATE=PRIVATE):
                result = prior.settlement(prepared)
            result["cached_grade_assignments"] = len(saved)
            (q.HERE / "MAX_QUALITY.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
            print({k: v for k, v in result.items() if k != "rows"})
