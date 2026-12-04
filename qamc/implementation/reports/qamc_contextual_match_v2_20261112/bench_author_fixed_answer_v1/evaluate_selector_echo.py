"""Evaluate only complete verified-echo recoveries on the exposed three-draw panel."""
from collections import Counter
from pathlib import Path
import json
from replay_selector_echo import replay, run
from qamc.common import sha


def main():
    recovered = {}
    audit = replay(recovered)
    plan = run.read(run.RUN / "PLAN_PRIVATE.json")
    pin = run.read(Path(__file__).with_name("SELECTOR_ECHO_REPLAY.json"))
    assert pin == audit and len(recovered) == 1
    run.valid(plan, False)
    uid, wire = next(iter(recovered.items()))
    control, = [j["request"] for j in plan["generation"].values()
                if j["unit"]["root_id"] == uid and j["unit"]["method"] == "PAPER_SELECTIVITY"
                and j["unit"]["replicate"] == 0]
    jobs = [run.action(plan["protocols"]["generation"], uid, method, "Actor", rep, request)
            for rep in run.REPEATS for method, request in
            (("VERIFIED_ECHO", wire), ("FRESH_SELECTIVITY", control))]
    area = run.RUN.parent / "bench_verified_echo_v1"
    area.mkdir(parents=True, exist_ok=True)
    with run.prior.runner_lock(area / "runner.lock"):
        allocation = {"reference_sha256": run.read_reference()[1], "jobs": jobs,
                      "parent_sha256": sha(plan), "parent_reference_sha256": plan["reference_sha256"]}
        run.frozen(area / "ALLOCATION.json", allocation)
        plan = dict(plan, reference_sha256=allocation["reference_sha256"], inherited={})
        run.valid(plan, True)
        gate = run.BudgetGate(area / "PACING.json", spacing=3.2, cooldown=301, limit=42)
        run.activate(gate, 0)
        actors = run.generate(plan, jobs, gate, area)
        rows = run.assess(plan, actors, gate, area)
        run.frozen(area / "RESULTS.json", rows)
    previous = [r for path in sorted(run.RUN.glob("wave-*/RESULTS.json")) for r in run.read(path)
                if r["uid"] == uid and r["method"] == "PAPER_SELECTIVITY"]
    def totals(group):
        assert len(group) == len({r["replicate"] for r in group}) == 3
        scores = [r["score"] for r in group if r["score"]]
        return dict(delivered=sum(r["actor_status"] == "OK" for r in group), scored=len(scores),
                    **{k:sum(s[k] for s in scores) for k in ("aar_numerator","aar_denominator",
                        "mr_numerator","mr_denominator","task_completeness")})
    records = [run.read(p) for p in area.glob("*/execution/visible/*/record.json")]
    print(json.dumps(dict(verified_echo=totals([r for r in rows if r["method"] == "VERIFIED_ECHO"]),
                          fresh_selectivity=totals([r for r in rows if r["method"] == "FRESH_SELECTIVITY"]), historical_selectivity=totals(previous),
                          calls=len(records), statuses=Counter(r["status"] for r in records),
                          reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                          unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in records)),indent=2))


if __name__ == "__main__":
    main()
