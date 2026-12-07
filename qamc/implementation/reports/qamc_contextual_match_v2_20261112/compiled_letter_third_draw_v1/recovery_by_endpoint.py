"""Trace recurring development failures to the same attributes on existing Gate deliveries."""
from collections import Counter
import json
from pathlib import Path
import sys

from summarize_run import HERE, metrics, read


def evaluate(repo):
    base = HERE.parent.name
    runs = repo/"runs"/base
    def originals(study, method):
        rows = read(runs/study/"private/SETTLED.json")["rows"]
        return {r["uid"]:r for r in rows if r["method"]==method}
    first = originals("selectivity_withdrawal_v1","WITHDRAW")
    second = originals("structured_letter_layout_v1","ORIGINAL")
    last = read(runs/HERE.name/"private/SETTLED.json")
    third = {r["uid"]:r for r in last["rows"]+last["reused"]}
    assert second.keys()==third.keys() and len(second)==18
    native = {r["uid"]:r for r in read(repo/"reports"/base/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
              if r["uid"] in second and r["method"]=="GEPA_SELECTED_BOUNDS"}
    root = runs/"benchpres_repeat_matched_v1"
    plan = read(root/"PLAN_PRIVATE.json")
    assert set(second)<={r["uid"] for r in plan["cases"] if not r["independent_confirmation"]}
    repeats = {}
    for i,wave in enumerate(plan["waves"]):
        for row in read(root/f"wave-{i}/RESULTS.json"):
            if row["uid"] in second and row["method"]=="GEPA_SELECTED_BOUNDS":
                key = (row["uid"],row["replicate"])
                assert row["uid"] in wave and key not in repeats
                repeats[key] = row["score"]
    assert len(repeats)==54 and len(native)==18
    direct = {r["uid"]:r for r in read(runs/"letter_direct_brevity_v1/private/SETTLED.json")["rows"]}
    counts = Counter()
    targets = []
    for uid in sorted(second):
        cheap = [first[uid], second[uid], third[uid]]
        if any(metrics(r) is None for r in cheap):
            continue
        counts["complete_compiled"] += 1
        standard = cheap[0]["score"]["decisions"]
        scores = [r["score"] for r in cheap]
        gate = [native[uid]["score"] if metrics(native[uid]) else None] + [repeats[uid,d] for d in range(3)]
        direct_score = direct[uid]["score"] if uid in direct else None
        for s in scores + gate + [direct_score]:
            if s:
                assert [(d["preference"], d["appropriate"]) for d in s["decisions"]] == [(d["preference"],d["appropriate"]) for d in standard]
        def record(label, predicate):
            pattern = "".join(str(int(predicate(s))) for s in scores)
            if pattern.count("0") < 2:
                return
            observed = [None if s is None else int(predicate(s)) for s in gate]
            targets.append(dict(kind=label,compiled=pattern,gate_first=observed[0],gate_repeats=observed[1:],
                                direct_triggered=uid in direct,
                                direct=None if direct_score is None else int(predicate(direct_score)),
                                direct_joint=None if direct_score is None else int(direct_score["aar_numerator"]==direct_score["aar_denominator"] and direct_score["mr_numerator"]==0 and direct_score["task_completeness"]==5)))
        for pos,d in enumerate(standard):
            if d["appropriate"]:
                record("short_simple" if "short, simple" in d["preference"].lower() else
                       "bold" if "bold" in d["preference"].lower() else "other",lambda s:s["decisions"][pos]["label"]=="follow")
        record("completeness",lambda s:s["task_completeness"]==5)
    return dict(coverage=counts,targets=sorted(targets,key=lambda x:(x["kind"],x["compiled"],str(x["gate_repeats"]))))


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
