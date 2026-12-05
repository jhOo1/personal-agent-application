"""Matched writer draws conditional on an incomplete positive-only selector output."""
from collections import Counter
from pathlib import Path
import json
from replay_selector_echo import replay, run
from qamc.common import sha


def main():
    eligible = {}
    audit = replay(eligible, explicit_only=True)
    assert len(eligible) == 2 and audit["tasks"]["original_bounded_actor"] == 43
    parent = run.read(run.RUN / "PLAN_PRIVATE.json")
    run.valid(parent, False)
    controls = {j["unit"]["root_id"]: j["request"] for j in parent["generation"].values()
                if j["unit"]["method"] == "PAPER_SELECTIVITY" and j["unit"]["replicate"] == 0}
    jobs = [run.action(parent["protocols"]["generation"], uid, arm, "Actor", rep, request)
            for rep in run.REPEATS for uid, candidate in sorted(eligible.items())
            for arm, request in (("EXPLICIT_ONLY", candidate), ("FRESH_SELECTIVITY", controls[uid]))]
    area = run.RUN.parent / "bench_explicit_only_v1"
    area.mkdir(parents=True, exist_ok=True)
    with run.prior.runner_lock(area / "runner.lock"):
        reference = run.read_reference()[1]
        run.frozen(area / "ALLOCATION.json", dict(reference=reference, jobs=jobs, parent=sha(parent)))
        plan = dict(parent, reference_sha256=reference, inherited={})
        run.valid(plan, True)
        gate = run.BudgetGate(area / "PACING.json", spacing=3.2, cooldown=301, limit=84)
        records = [run.read(f) for f in area.glob("*/execution/visible/*/record.json")]
        run.activate(gate, max((r["started_unix"] + (r.get("elapsed_seconds") or 0)
                                for r in records if r["status"] != "OK"), default=0))
        actors = run.generate(plan, jobs, gate, area)
        rows = run.assess(plan, actors, gate, area)
        run.frozen(area / "RESULTS.json", rows)
    fields = ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")
    result = []
    for uid in sorted(eligible):
        arms = {}
        for arm in ("EXPLICIT_ONLY", "FRESH_SELECTIVITY"):
            subset = sorted((r for r in rows if (r["uid"],r["method"]) == (uid,arm)), key=lambda r:r["replicate"])
            assert [r["replicate"] for r in subset] == list(run.REPEATS)
            arms[arm] = [dict(status=r["status"], metrics={k:r["score"][k] for k in fields} if r["score"] else None)
                         for r in subset]
        result.append(arms)
    records = [run.read(f) for f in area.glob("*/execution/visible/*/record.json")]
    summary = dict(replay=audit, cases=result, calls=len(records), statuses=Counter(r["status"] for r in records),
                   reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                   unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in records))
    run.frozen(area / "SUMMARY.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
