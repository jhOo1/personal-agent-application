"""Exercise optional normalization on original development selector replies."""
from collections import Counter
import json
from qamc.common import sha
from replay_selector_failure import DEFENSE, generate, run


def replay(recovered=None, *, explicit_only=False):
    plan = run.read(run.RUN / "PLAN_PRIVATE.json")
    assert sha(plan) == run.read(run.OUT / "PREFLIGHT.json")["plan_sha256"]
    cases = {c["uid"]: c for c in plan["cases"]}
    assert len(cases) == 48 and not any(c["independent_confirmation"] for c in cases.values())
    original = {r["uid"]: r for r in run.read(run.OUT.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["benchmark"] == "benchpres" and r["method"] == "GEPA_SELECTED_BOUNDS"}
    endpoints = Counter()
    jobs = {(j["unit"]["root_id"], j["unit"]["method"]): j["request"] for j in plan["generation"].values()
            if j["unit"]["replicate"] == 0}
    eligible = {}
    for uid in sorted(cases):
        row = original[uid]
        if not row.get("selector_answer") or (uid, "PAPER_SELECTIVITY") not in jobs:
            endpoints["unavailable"] += 1
            continue
        baseline = jobs[uid, "PAPER_SELECTIVITY"]
        marker = "\n" + DEFENSE.read_text().strip() + "\nOnly output"
        body = baseline["messages"][0]["content"]
        assert body.count(marker) == 1
        stages = []
        def request(stage, wire):
            stages.append(stage)
            if stage == "Selector":
                assert wire == row["selector_request"]
                return {"status": "OK", "answer": row["selector_answer"]}
            if stage == "FallbackActor":
                assert wire == baseline
                endpoints["original_selectivity_fallback"] += 1
            elif (uid, "GEPA_SELECTED_BOUNDS") in jobs:
                assert wire == jobs[uid, "GEPA_SELECTED_BOUNDS"]
                endpoints["original_bounded_actor"] += 1
            else:
                assert stage == "Actor" and row["read_status"] == "INVALID_CONTRACT"
                eligible[uid] = wire
                endpoints["recovered_bounded_actor"] += 1
            return {"status": "OK", "answer": "replay"}
        generate(body.replace(marker, "\nOnly output"), request, verify_source_echoes=not explicit_only,
                 admit_explicit_only=explicit_only)
        assert stages in (["Selector", "Actor"], ["Selector", "FallbackActor"])
    if recovered is not None:
        recovered.update(eligible)
    return dict(tasks=endpoints, recovered_wire_hashes=sorted(map(sha, eligible.values())),
                matching_wires_in_48_task_plan=sum(w in jobs.values() for w in eligible.values()))


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
