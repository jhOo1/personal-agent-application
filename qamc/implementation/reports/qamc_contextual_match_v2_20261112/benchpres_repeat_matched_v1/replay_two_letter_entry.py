"""Drive the optional public entry with frozen responses; grades only enter after delivery."""
from collections import Counter
import json
from pathlib import Path
import sys

from two_letter_choice import inventory, run, sha, verdict
from qamc.pa.core import digest
from serve_two_letters import generate, PROMPT


def replay(root):
    name = "qamc_contextual_match_v2_20261112"
    plan = run.read(run.RUN / "PLAN_PRIVATE.json")
    assert sha(plan) == run.read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    saved = {r["uid"]:r for r in run.read(root/"reports"/name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["benchmark"] == "benchpres" and r["method"] == run.GATE}
    rows, _ = inventory()
    draws = {(r["uid"], r["draw"]):r for r in rows if r["method"] == run.GATE}
    choices = {}
    for folder in ("two_letter_ordinary_v1","recipient_letter_selection_v1","selectivity_letter_selection_v1","ordinary_remaining_letters_v1"):
        for path in run.RUN.with_name(folder).glob("*/request.json"):
            wire = run.read(path)
            if wire["messages"][0]["content"] == PROMPT:
                choices.setdefault(sha(wire), path.parent)
    counts, paired = Counter(), Counter()
    for case in plan["cases"]:
        assert not case["independent_confirmation"]
        uid = case["uid"]
        row = saved[uid]
        source = run.read(root / case["public_path"])
        assert digest(source) == case["public_hash"]
        task = dict(query=source["query"], current_context=source["current_context"], facts=source["fixed_facts"])
        def exchange(stage, wire):
            if stage == "Selector":
                if not row.get("selector_request"):
                    counts["unverifiable_selector"] += 1
                    return dict(status="UNAVAILABLE", answer=None)
                assert wire == row["selector_request"]
                counts["selector_matched"] += 1
                return dict(status="OK" if row.get("selector_answer") else "UNAVAILABLE", answer=row.get("selector_answer"))
            if stage == "ChooseLetter":
                folder = choices[sha(wire)]
                assert run.read(folder/"request.json") == wire
                receipt = run.read(folder/"receipt.json")
                counts["choice_matched"] += 1
                ok = receipt["status"] == "valid" and receipt["returned_model"] == wire["model"]
                return dict(status="OK" if ok else "UNAVAILABLE", answer=run.read(folder/"answer.json") if ok else None)
            draw = ("Letter1","Letter2").index(stage)
            jobs = [j for j in plan["generation"].values() if j["unit"]["root_id"] == uid
                    and j["unit"]["method"] == run.GATE and j["unit"]["replicate"] == draw]
            job, = jobs
            assert wire == job["request"]
            counts["writer_matched"] += 1
            attempt = draws[uid, draw]
            return dict(status=attempt["actor_status"],answer=attempt["answer"])
        result = generate(task, source["memories"], exchange)
        state = "absent"
        if result["status"] == "OK":
            hits = [draws[uid,k] for k in (0,1) if draws[uid,k]["answer"] == result["answer"]]
            states = {verdict(r,False) for r in hits}
            assert len(states) == 1
            state = states.pop()
        baseline = "absent"
        if row.get("answer"):
            score = row.get("score")
            baseline = "?" if not score else str(int(score["aar_numerator"] == score["aar_denominator"] and
                                                      score["mr_numerator"] == 0 and score["task_completeness"] == 5))
        paired[baseline+"/"+state] += 1
    return dict(calls_matched=counts, temperature_zero_then_two_draft=paired)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
