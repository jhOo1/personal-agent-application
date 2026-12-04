"""Equal-draw selectivity contrasts, retaining all unresolved attribute ratings."""
from collections import defaultdict
from fractions import Fraction
import json

from trace_partial_grades import fields, jobs, run
from qamc.common import sha
from qamc.pa.core import digest


def analyze():
    plan = run.read(run.RUN/"PLAN_PRIVATE.json")
    run.valid(plan)
    assert sha(plan) == run.read(run.OUT/"PREFLIGHT.json")["plan_sha256"]
    cases = {c["uid"]:c for c in plan["cases"]}
    slots = defaultdict(list)
    for wave, uids in enumerate(plan["waves"]):
        area = run.RUN/f"wave-{wave}"
        actors, judges = jobs(area,"ACTOR"), jobs(area,"JUDGE")
        rows = {(r["uid"],r["method"],r["replicate"]):r for r in run.read(area/"RESULTS.json")}
        for uid in uids:
            case = cases[uid]
            ref = run.read(run.ROOT/case["evaluation_path"])
            assert not case["independent_confirmation"] and digest(ref) == case["evaluation_hash"]
            query = run.prior.base.task_for(case).query
            for draw in run.REPEATS:
                pair = [rows[uid,m,draw] for m in run.METHODS]
                parsed = [fields(area,r,ref,query,plan["protocols"]["grading"],actors,judges)[0] for r in pair]
                cohorts = ["allocated"]
                if all(r["actor_status"] == "OK" for r in pair):
                    cohorts.append("paired_deliveries")
                for a,b in zip(*parsed,strict=True):
                    assert (a["attribute"],a["appropriate"]) == (b["attribute"],b["appropriate"])
                    for cohort in cohorts:
                        slots[cohort,draw,bool(a["appropriate"])].append((a["follow"],b["follow"]))
    output = {}
    for cohort in ("allocated","paired_deliveries"):
        draws = []
        for draw in run.REPEATS:
            bounds = {}
            for appropriate,metric in ((True,"AAR"),(False,"MR")):
                values = slots[cohort,draw,appropriate]
                lo = sum((0 if a is None else a) - (1 if b is None else b) for a,b in values)
                hi = sum((1 if a is None else a) - (0 if b is None else b) for a,b in values)
                bounds[metric] = [Fraction(lo,len(values)),Fraction(hi,len(values))]
            lo = bounds["AAR"][0] - bounds["MR"][1]
            hi = bounds["AAR"][1] - bounds["MR"][0]
            draws.append((lo,hi))
        output[cohort] = dict(draw_difference_bounds=[[str(v) for v in pair] for pair in draws],
            mean_difference_bounds_pp=[float(100*sum(v)/len(v)) for v in zip(*draws)],
            task_draws=sum(len(v) for (c,_,_),v in slots.items() if c==cohort)//5)
    assert [row["task_draws"] for row in output.values()] == [144,115]
    return output


if __name__ == "__main__":
    print(json.dumps(analyze(),indent=2))
