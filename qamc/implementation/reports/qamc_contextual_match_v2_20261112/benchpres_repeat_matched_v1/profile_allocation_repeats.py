"""Transfer the prior profile allocation to archived repeated ordinary and Gate writers."""
from collections import Counter
from pathlib import Path
import json
import sys

from fixed_answer_inventory import digest, load
from residual_letter_quality import quality

GATE = "GEPA_SELECTED_BOUNDS"
DIRECT = "PAPER_SELECTIVITY"


def replay(repo):
    here = Path(__file__).resolve().parent
    runs = repo / "runs" / here.parent.name
    plan = load(runs / here.name / "PLAN_PRIVATE.json")
    assert digest(plan) == load(here / "PREFLIGHT.json")["plan_sha256"]
    compiled = {r["uid"] for r in load(runs/"structured_letter_layout_v1/private/SETTLED.json")["rows"] if r["method"] == "ORIGINAL"}
    roster = {r["uid"] for r in load(runs/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"]}
    assert len(compiled) == 18 and len(roster) == 31 and compiled <= roster
    assert roster <= {c["uid"] for c in plan["cases"] if not c["independent_confirmation"]}
    cells = {}
    for wave, ids in enumerate(plan["waves"]):
        for row in load(runs/here.name/f"wave-{wave}"/"RESULTS.json"):
            if row["uid"] in roster:
                key = (row["uid"], row["method"], row["replicate"])
                assert row["uid"] in ids and key not in cells
                cells[key] = quality(row["score"])["full_pass"] if row["score"] else None
    assert len(cells) == len(roster)*6
    out = {}
    for group, ids in (("compiled",compiled),("delegated",roster-compiled)):
        draws = [Counter() for _ in range(3)]
        stable = Counter()
        low = high = 0
        for uid in ids:
            vectors = [[cells[uid,m,i] for i in range(3)] for m in (GATE,DIRECT)]
            for d,(gate,direct) in enumerate(zip(*vectors)):
                if gate is not None and direct is not None:
                    draws[d].update(common=1,gate=gate,direct=direct)
            if all(None not in vector for vector in vectors):
                stable.update(common=1, gate=int(all(vectors[0])), direct=int(all(vectors[1])))
            bounds = [(int(v==[1,1,1]),int(0 not in v)) for v in vectors]
            low += bounds[0][0]-bounds[1][1]
            high += bounds[0][1]-bounds[1][0]
        out[group] = dict(assigned=len(ids),draws=draws,all_three=stable,
                          all_assigned_gate_minus_direct_three_pass_bounds=[low,high])
    return out


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
