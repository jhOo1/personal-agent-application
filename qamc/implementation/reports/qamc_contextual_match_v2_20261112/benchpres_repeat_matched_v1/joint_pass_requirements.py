"""Separate evaluation requirements on paired completed letters; bound missing draws."""
import json
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

from fixed_answer_inventory import digest, load


def bounds(patterns):
    pairs = Counter()
    for pattern, count in patterns.items():
        gate, external = pattern.split("/")
        assert len(gate) == len(external) == 3 and set(gate+external) <= set("01?")
        for pair in zip(gate, external):
            pairs["".join(pair)] += count
    assert sum(pairs.values()) == 144
    return {
        "pairs": dict(pairs),
        "gate_pass": [sum(n for k,n in pairs.items() if k[0]=="1"),
                      sum(n for k,n in pairs.items() if k[0]!="0")],
        "external_pass": [sum(n for k,n in pairs.items() if k[1]=="1"),
                          sum(n for k,n in pairs.items() if k[1]!="0")],
        "net": [sum(n*(int(k[0]=="1")-int(k[1]!="0")) for k,n in pairs.items()),
                sum(n*(int(k[0]!="0")-int(k[1]=="1")) for k,n in pairs.items())],
    }


def checks(score):
    return dict(applicable=score["aar_numerator"] == score["aar_denominator"],
                suppression=score["mr_numerator"] == 0,
                completeness=score["task_completeness"] == 5)


def audit(root):
    here = Path(__file__).resolve().parent
    folder = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(folder / "PLAN_PRIVATE.json")
    assert digest(plan) == load(here / "PREFLIGHT.json")["plan_sha256"]
    assert all(not c["independent_confirmation"] for c in plan["cases"])
    fields = ("applicable", "suppression", "completeness")
    metrics = {"+".join(subset): Counter() for size in (1,2,3) for subset in combinations(fields,size)}
    complete = 0
    for i, roster in enumerate(plan["waves"]):
        rows = load(folder / f"wave-{i}" / "RESULTS.json")
        index = {(r["uid"],r["method"],r["replicate"]):r["score"] for r in rows}
        assert len(index) == len(rows) == len(roster)*6
        for uid in roster:
            for k in range(3):
                scores = [index[uid,m,k] for m in ("GEPA_SELECTED_BOUNDS","PAPER_SELECTIVITY")]
                if None in scores:
                    continue
                complete += 1
                left,right = map(checks,scores)
                for name, tally in metrics.items():
                    subset = name.split("+")
                    g = all(left[f] for f in subset)
                    e = all(right[f] for f in subset)
                    tally.update(gate=g,external=e,gate_only=g and not e,external_only=e and not g)
    assert complete == 106
    partial = load(here / "PARTIAL_LETTER_BOUNDS.json")
    full = {name:bounds(row["paired_draw_patterns"]) for name,row in partial.items()}
    return dict(complete_pairs=complete, requirements=metrics, full_assignment=full)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
