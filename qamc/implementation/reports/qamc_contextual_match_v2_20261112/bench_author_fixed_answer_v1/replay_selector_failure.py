"""Reuse exact writing requests on exposed tasks with a saved invalid proposal."""
from collections import Counter
import json
from pathlib import Path
from qamc.common import sha
from selector_failure_fallback import DEFENSE, generate
from trace_misuse import run


def analyze():
    plan = run.read(run.RUN/"PLAN_PRIVATE.json")
    assert sha(plan) == run.read(run.OUT/"PREFLIGHT.json")["plan_sha256"]
    original = {r["uid"]:r for r in run.read(run.OUT.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["method"]=="GEPA_SELECTED_BOUNDS" and r["benchmark"]=="benchpres"}
    unavailable = {r["unit"]["root_id"] for r in plan["unavailable"]}
    cases = {c["uid"]:c for c in plan["cases"]}
    results = {(r["uid"],r["method"],r["replicate"]):r for w in range(6)
               for r in run.read(run.RUN/f"wave-{w}/RESULTS.json")}
    responses = {p.stem:run.read(p) for p in run.RUN.glob("wave-*/generation/outputs/*.json")}
    eligible = {u for u in unavailable if original[u]["read_status"]=="INVALID_CONTRACT"
                and original[u]["selector_answer"] and original[u]["actor_status"]=="NOT_ISSUED"}
    counts = Counter()
    preserved = Counter()
    for key,job in plan["generation"].items():
        unit = job["unit"]
        uid = unit["root_id"]
        if (uid in unavailable and uid not in eligible) or unit["method"]!="PAPER_SELECTIVITY":
            continue
        assert not cases[uid]["independent_confirmation"]
        wire = job["request"]
        marker = "\n"+DEFENSE.read_text().strip()+"\nOnly output"
        body = wire["messages"][0]["content"]
        assert body.count(marker)==1
        prompt = body.replace(marker,"\nOnly output")
        stages = []
        def request(stage, built):
            stages.append(stage)
            if stage=="Selector":
                assert built==original[uid]["selector_request"]
                return dict(status="OK",answer=original[uid]["selector_answer"])
            if uid in eligible:
                assert stage=="FallbackActor" and wire==built
                record = responses[key]
                assert record["unit"]==unit
            else:
                assert stage=="Actor"
                gate_key, = [k for k,j in plan["generation"].items() if j["unit"]["root_id"]==uid
                             and j["unit"]["method"]=="GEPA_SELECTED_BOUNDS" and j["unit"]["replicate"]==unit["replicate"]]
                assert built==plan["generation"][gate_key]["request"]
                record = responses[gate_key]
                assert record["unit"]==plan["generation"][gate_key]["unit"]
            assert sha(built)==record["request_sha256"]
            return record
        result = generate(prompt,request)
        if uid not in eligible:
            assert stages == ["Selector","Actor"]
            preserved[result["status"]] += 1
            continue
        assert stages == ["Selector","FallbackActor"]
        counts["replayed"] += 1
        counts["delivered"] += result["status"]=="OK"
        score = results[uid,unit["method"],unit["replicate"]]["score"]
        if score:
            counts["fully_graded"] += 1
            for k in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"):
                counts[k] += score[k]
    gate = [r for (_,m,_),r in results.items() if m=="GEPA_SELECTED_BOUNDS"]
    assert len(gate)==144 and counts["replayed"]==3*len(eligible)
    return dict(preserved_actor_status=preserved, eligible_tasks=len(eligible), eligible_profiles=len({cases[u]["analysis_group_id"] for u in eligible}),
                totals=counts, baseline_delivered=sum(r["actor_status"]=="OK" for r in gate),
                baseline_complete=sum(r["score"] is not None for r in gate), allocated=len(gate))


if __name__=="__main__":
    print(json.dumps(analyze(),indent=2))
