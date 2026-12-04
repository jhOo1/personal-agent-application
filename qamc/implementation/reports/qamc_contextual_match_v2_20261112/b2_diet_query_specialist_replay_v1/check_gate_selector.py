"""Hold the bounded writer implementation fixed and cross two deployed selectors."""
from collections import Counter, defaultdict
import json

from qamc.common import sha
from qamc.contextual_match import goal_effect, goal_effect_gepa
from qamc.pa.core import Memory, PublicTask
from replay import HERE, ROOT, read
from serve_correspondence import assets, correspondence, generate_bounded


def main():
    pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    rows = {(r["uid"], r["method"]): r for r in read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")}
    scores = defaultdict(lambda: defaultdict(Counter))
    coverage = Counter()
    prompts, bridge = assets()
    for uid, c in pin["cards"].items():
        task = c["task"]
        if not correspondence(task["query"]) or c["domain"] != "BenchPreS":
            continue
        baseline, alternate = (rows[uid, m] for m in ("GEPA_SELECTED_BOUNDS", "GOAL_EFFECT_GEPA"))
        public = PublicTask("", task["query"], tuple(Memory(s["memory_id"], s["text"]) for s in c["sources"]),
                            task["current_context"], tuple(task["facts"]))
        assert goal_effect.selector_request(public) == alternate["selector_request"]
        coverage["assigned"] += 1
        if alternate["actor_status"] != "OK":
            coverage["no_alternate_answer"] += 1
            continue
        def recover(stage, wire):
            assert wire == baseline[stage.lower() + "_request"]
            return {"status": "OK", "answer": baseline["selector_answer"] if stage == "Selector" else baseline["answer"]}
        assert generate_bounded(task, c["sources"], recover)["answer"] == baseline["answer"]
        alt = goal_effect_gepa.actor(public, alternate["selector_answer"], prompts, bridge)["request"]
        assert alt == alternate["actor_request"]
        if any(not r["score"] or len(r["judge_statuses"]) != 6 or set(r["judge_statuses"].values()) != {"OK"}
               for r in (baseline, alternate)):
            coverage["missing_score"] += 1
            continue
        original = baseline["actor_request"]
        same_sources = original["messages"][0] == alt["messages"][0]
        group = "identical_writer_request" if original == alt else "same_sources_different_guidance" if same_sources else "different_sources"
        coverage[group] += 1
        for name, r in (("gate", baseline), ("effect", alternate)):
            s = r["score"]
            for segment in ("all_pairs", group):
                totals = scores[segment][name]
                for k in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"):
                    totals[k] += s[k]
                totals["joint"] += int(s["aar_numerator"] == s["aar_denominator"] and not s["mr_numerator"] and s["task_completeness"] == 5)
    print(json.dumps(dict(coverage=coverage, scores=scores), indent=2))


if __name__ == "__main__":
    main()
