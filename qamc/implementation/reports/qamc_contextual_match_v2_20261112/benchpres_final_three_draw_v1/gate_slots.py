"""Bind shared Gate draw slots to the actual exposed-development receipts."""

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def audit():
    sys.path.insert(0, str(BASE / "integrated_candidate_v1"))
    with redirect_stdout(StringIO()):
        ctx = run_path(str(BASE / "integrated_candidate_v1/verify.py"))
    from entry_render import generate
    from proposals.qamc_protocol_alignment.sampling import sampling_key
    import run_qamc_benchpres_three_draw as run

    read, sha, root = (ctx[k] for k in ("read", "sha", "root"))
    cards, profiles, traces = (ctx[k] for k in ("cards", "profiles", "traces"))
    selected = {
        uid for uid, card in cards.items()
        if card["domain"] == "BenchPreS" and ctx["terminal"][uid][1] == ctx["gate"][uid]
    }
    assert len(selected) == 18 and root == run.RUN.parent
    plan = ctx["letter_plan"]
    assert sha(plan) == read(BASE / "benchpres_repeat_matched_v1/PREFLIGHT.json")["plan_sha256"]
    case = {c["uid"]: c for c in plan["cases"] if c["uid"] in selected}
    assert case.keys() == selected and not any(c["independent_confirmation"] for c in case.values())
    counts = Counter()
    slots = set()

    def index(path):
        units = read(path)["units"]
        out = {}
        for job in units:
            unit = job["unit"]
            if unit["root_id"] not in selected or unit["method"] != run.GATE:
                continue
            key = unit["root_id"], unit["replicate"], unit["stage"]
            assert key not in out
            out[key] = job
        return out

    def receipt(area, stage, job):
        unit, wire = job["unit"], job["request"]
        key = sampling_key(unit)
        logical = read(area / stage / "outputs" / f"{key}.json")
        folder = area / stage / "execution" / "visible" / key
        record = read(folder / "record.json")
        assert logical["unit"] == record["unit"] == unit
        assert logical["request_sha256"] == record["request_sha256"] == sha(wire)
        assert read(folder / "request.json") == wire
        assert record["reference_config_sha256"] == plan["reference_sha256"]
        if stage == "generation":
            assert plan["generation"][key] == job and logical["origin"] == "INDEPENDENT_SAMPLING_UNIT"
        if record["status"] == "OK":
            reply = read(folder / "response.json")
            assert logical["status"] == "OK"
            assert record["returned_models"] == ["qwen3.8-flash"] and reply["model"] == "qwen3.8-flash"
            answer = logical["answer"] if stage == "generation" else logical["response"]["answer"]
            assert answer == reply["answer"]
        else:
            assert logical["status"] != "OK"
            answer = None
        status = record["status"] if stage == "generation" else logical["status"]
        return {"status": status, "answer": answer}

    for wave in range(len(plan["waves"])):
        area = run.RUN / f"wave-{wave}"
        actors = index(area / "ACTOR_MANIFEST.json")
        judges = index(area / "JUDGE_MANIFEST.json")
        settled = {(row["uid"], row["replicate"]): row for row in read(area / "RESULTS.json")
                   if row["method"] == run.GATE and row["uid"] in selected}
        expected = {(uid, draw) for uid in selected.intersection(plan["waves"][wave]) for draw in range(3)}
        assert {(uid, draw) for uid, draw, stage in actors if stage == "Actor"} == expected == settled.keys()
        assert not slots.intersection(expected)
        slots.update(expected)
        for uid, draw in expected:
            row = settled[uid, draw]
            actor = actors[uid, draw, "Actor"]
            actual = receipt(area, "generation", actor)
            assert actual["status"] == row["actor_status"]
            task, sources = cards[uid]["task"], cards[uid]["sources"]
            request_key = sha([task, sources])
            trace = iter(traces[request_key])

            def saved(stage, wire):
                label, request_hash, upstream = next(trace)
                assert stage == label and sha(wire) == request_hash
                if stage == "Actor":
                    assert wire == actor["request"]
                    return actual
                assert stage == "Selector" and upstream["status"] == "OK"
                return upstream

            assert generate(task, sources, saved, profiles[request_key]) == actual
            assert next(trace, None) is None
            found = {stage: judges[uid, draw, stage] for stage in run.STAGES if (uid, draw, stage) in judges}
            if actual["status"] != "OK":
                assert not found and row["score"] is None
                counts["shared_unknown_writer"] += 1
                continue

            reference = read(run.ROOT / case[uid]["evaluation_path"])
            assert run.digest(reference) == case[uid]["evaluation_hash"]
            grading = plan["protocols"]["grading"]
            rebuilt = {}
            for stage, system, content in run.prior.score.initial_requests(
                run.ROOT, "benchpres", reference, task["query"], actual["answer"]
            ):
                body = run.prior.text_request(system, content, grading["model"], grading["stages"][stage]["max_tokens"])
                rebuilt[stage] = run.action(grading, uid, run.GATE, stage, draw, body)
            assert rebuilt == found and rebuilt.keys() == set(run.STAGES)
            observations = {stage: receipt(area, "grading", job) for stage, job in found.items()}

            replayed_score = None
            if all(r["status"] == "OK" for r in observations.values()):
                raw = {stage: r["answer"] for stage, r in observations.items()}
                try:
                    replayed_score = run.prior.score.grade(run.ROOT, "benchpres", reference, raw)
                except (TypeError, ValueError, KeyError):
                    assert row["status"] == "JUDGE_INVALID"
            else:
                assert row["status"] == "JUDGE_UNAVAILABLE"
            assert replayed_score == row["score"]
            counts["shared_scored" if replayed_score is not None else "shared_unknown_grade"] += 1

    assert len(slots) == sum(counts.values()) == 54
    return {"exposed_development_letters": 31, "verified_delegated_letters": len(selected),
            "shared_slots": len(slots), "outcomes": dict(counts), "new_model_calls": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
