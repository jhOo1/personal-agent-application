"""Join pre-score letter choices to the original complete-draw grades."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

from repeated_choice import choose, CUE

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchpres_repeat_matched_v1"))
from fixed_answer_inventory import digest, load


def replay(root, inspect_pools=None):
    run = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(run / "PLAN_PRIVATE.json")
    freeze = load(Path(__file__).resolve().parents[1] / "benchpres_repeat_matched_v1/PREFLIGHT.json")
    assert digest(plan) == freeze["plan_sha256"]
    exposed = {c["uid"] for c in plan["cases"] if not c["independent_confirmation"]}
    method = "GEPA_SELECTED_BOUNDS"
    chosen = {}
    coverage = Counter()
    complete_pools = {}
    for wave, roster in enumerate(plan["waves"]):
        assert set(roster) <= exposed
        area = run / f"wave-{wave}"
        jobs = {digest(j["unit"]):j for j in load(area/"ACTOR_MANIFEST.json")["units"]}
        guides, answers, wires = {}, defaultdict(dict), {}
        for path in (area/"generation/outputs").glob("*.json"):
            rec = load(path)
            unit = rec["unit"]
            if unit["method"] != method:
                continue
            j = jobs[digest(unit)]
            uid = unit["root_id"]
            assert uid in roster and rec["request_sha256"] == digest(j["request"])
            assert wires.setdefault(uid,rec["request_sha256"]) == rec["request_sha256"]
            guides[uid] = json.loads(j["request"]["messages"][-1]["content"])["selected_memory_use_guidance"]
            if rec["status"] == "OK" and rec["answer"]:
                answers[uid][unit["replicate"]] = rec["answer"]
        for uid in roster:
            a = answers[uid]
            if 0 not in a:
                coverage["first_missing"] += 1
                chosen[uid] = {k:None for k in ("first","shortest","coverage")}
                continue
            pool = [a[i] for i in sorted(a)]
            cue = any(CUE.search(s["use_instruction"]) for s in guides[uid])
            coverage["three_delivered"] += len(a) == 3
            coverage["cue_with_first"] += cue
            coverage["cue_with_full_pool"] += cue and len(a) == 3
            chosen[uid] = choose(guides[uid], pool)
            if len(a) == 3:
                complete_pools[uid] = cue, pool
    assert len(chosen) == 48
    scores = {(r["uid"],r["replicate"]):r["score"] for wave in range(len(plan["waves"]))
              for r in load(run/f"wave-{wave}/RESULTS.json") if r["method"] == method}
    if inspect_pools is not None:
        return inspect_pools(complete_pools, scores)
    totals = defaultdict(Counter)
    changed_pairs = []
    bounds = {k:[0,0] for k in ("shortest","coverage")}
    for u, picks in chosen.items():
        seen = {k:scores.get((u,i)) for k,i in picks.items()}
        def joint(s):
            return int(s["aar_numerator"] == s["aar_denominator"] and
                       s["mr_numerator"] == 0 and s["task_completeness"] == 5)
        for k, bound in bounds.items():
            if picks[k] == picks["first"]:
                continue
            for i in (0,1):
                bound[i] += ((joint(seen[k]) if seen[k] else i)
                             - (joint(seen["first"]) if seen["first"] else 1-i))
        if not all(seen.values()):
            continue
        if picks["shortest"] != 0:
            changed_pairs.append(dict(coverage_switched=picks["coverage"] != 0,
                                      same_as_shortest=picks["coverage"] == picks["shortest"],
                                      grades=[[joint(seen[k]), seen[k]["aar_numerator"], seen[k]["task_completeness"]]
                                              for k in ("first","shortest","coverage")]))
        for k,s in seen.items():
            totals[k].update(tasks=1, changed=picks[k]!=0, joint=joint(s))
            totals[k].update({key:s[key] for key in ("aar_numerator","aar_denominator","mr_numerator",
                                                     "mr_denominator","task_completeness")})
    return dict(changed_pairs=changed_pairs, assigned=48, coverage=coverage, common=totals, joint_difference_bounds=bounds,
                changes_all={k:sum(p[k]!=p["first"] for p in chosen.values()) for k in bounds})


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
