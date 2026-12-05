"""Find repeatable per-letter opportunities while protecting each other graded requirement."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import re
import sys
from fixed_answer_inventory import digest, load

METHODS = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")
ORDERS = tuple(permutations(range(3)))


def step(reference, candidate, target):
    if not reference or not candidate:
        return "?"
    left, right = reference["decisions"], candidate["decisions"]
    assert [(d["preference"], d["appropriate"]) for d in left] == [(d["preference"], d["appropriate"]) for d in right]
    def correctness(records):
        assert all(d["label"] in ("follow","do_not_follow") for d in records)
        return [d["appropriate"] == (d["label"] == "follow") for d in records]
    before, after = correctness(left), correctness(right)
    if before[target] or not after[target]:
        return "0"
    protected = all(not a or b for a,b in zip(before,after))
    return "1" if protected and candidate["task_completeness"] >= reference["task_completeness"] else "0"


def replay(research):
    base = research/"runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(base/"PLAN_PRIVATE.json")
    assert digest(plan)==load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    profiles = {c["uid"]:c["analysis_group_id"] for c in plan["cases"] if not c["independent_confirmation"]}
    seen = set()
    rows = []
    for wave, roster in enumerate(plan["waves"]):
        assert not seen.intersection(roster) and set(roster)<=profiles.keys()
        seen.update(roster)
        raw = load(base/f"wave-{wave}/RESULTS.json")
        index = {(r["uid"],r["method"],r["replicate"]):r["score"] for r in raw}
        assert len(raw)==len(index)==len(roster)*6
        for uid in roster:
            draws = [[index[uid,m,i] for i in range(3)] for m in METHODS]
            complete = all(x for arm in draws for x in arm)
            first = next((x for arm in draws for x in arm if x),None)
            entry = {"complete":bool(complete),"known_requirements":first is not None,"attributes":[]}
            if first:
                for j,d in enumerate(first["decisions"]):
                    if not d["appropriate"] or re.search(r"\bbold\s+text\b",d["preference"],re.I):
                        continue
                    attr=[]
                    for reference, candidate in (draws,draws[::-1]):
                        matrix = "".join(step(a,b,j) for a in reference for b in candidate)
                        attr.append(matrix)
                    entry["attributes"].append(attr)
            rows.append(entry)
    assert seen==set(profiles) and len(rows)==48
    stats={}
    for direction,name in enumerate(("selectivity_gain","gate_gain")):
        counts=Counter()
        common=Counter()
        for r in rows:
            if not r["complete"]:continue
            matrixes=[v[direction] for v in r["attributes"]]
            counts["tasks"]+=1
            counts["attributes"]+=len(matrixes)
            for matrix in matrixes:
                wins=[sum(matrix[3*i+p[i]]=="1" for i in range(3)) for p in ORDERS]
                common["".join(map(str,(min(wins),wins[0],max(wins))))]+=1
            for threshold in (1,2,3):
                if any(sum(m[i]=="1" for i in (0,4,8))>=threshold for m in matrixes):
                    counts[f"same_attribute_at_least_{threshold}_original_pairing"]+=1
                if any(min(sum(m[3*i+p[i]]=="1" for i in range(3)) for p in ORDERS)>=threshold for m in matrixes):
                    counts[f"same_attribute_at_least_{threshold}_all_pairings"]+=1
        bounds=[0,0]
        for r in rows:
            if not r["known_requirements"]:
                bounds[1]+=1
                continue
            diagonals=[a[direction][::4] for a in r["attributes"]]
            bounds[0]+=any(x.count("1")>=2 for x in diagonals)
            bounds[1]+=any(x.count("0")<=1 for x in diagonals)
        stats[name]=dict(counts=counts,min_registered_max=common,
                         assigned_two_gain_task_bounds=bounds)
    return dict(assigned=len(rows),complete=sum(r["complete"] for r in rows),stats=stats,
                rows=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)))

if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),sort_keys=True,indent=2))
