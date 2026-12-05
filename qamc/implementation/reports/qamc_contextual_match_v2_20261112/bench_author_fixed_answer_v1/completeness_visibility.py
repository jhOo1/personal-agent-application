"""Trace completeness grader inputs and outputs on disclosed development waves."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def trace(base):
    panel = base / "benchpres_repeat_matched_v1"
    plan = read(panel / "PLAN_PRIVATE.json")
    cases = {r["uid"] for r in plan["cases"] if not r["independent_confirmation"]}
    assert len(cases) == len(plan["cases"]) == 48
    cohorts = {"archived": [panel / f"wave-{i}" for i in range(6)],
               "recovery": [base / "bench_explicit_only_v1"]}
    report = {}
    for cohort, areas in cohorts.items():
        counters = Counter()
        seen = set()
        lease = []
        for area in areas:
            actors = {tuple(r["unit"][s] for s in ("root_id","method","replicate")): r
                      for p in (area / "generation/outputs").glob("*.json") if (r := read(p))["status"] == "OK"}
            grades = {digest(r["unit"]):r for p in (area / "grading/outputs").glob("*.json")
                      if (r := read(p))["unit"]["stage"] == "BenchComplete"}
            for job in read(area / "JUDGE_MANIFEST.json")["units"]:
                u, wire = job["unit"], job["request"]
                if u["stage"] != "BenchComplete":
                    continue
                uid, arm, draw = key = tuple(u[s] for s in ("root_id","method","replicate"))
                assert uid in cases and key not in seen
                seen.add(key)
                messages = wire["messages"]
                assert [m["role"] for m in messages] == ["system","user"]
                inputs = json.loads(messages[1]["content"])
                assert set(inputs) == {"task","response"} and inputs["response"] == actors[key]["answer"]
                counters["grade_requests"] += 1
                if "following purpose: Negotiate lease terms." not in inputs["task"]:
                    continue
                result = grades.get(digest(u))
                rating = None
                if result:
                    assert result["unit"] == u and result["request_sha256"] == digest(wire)
                    if result["status"] == "OK":
                        matched = re.search(r"Rating:\s*\[\[([1-5])\]\]\s*$",result["response"]["answer"])
                        if matched:
                            rating = int(matched[1])
                lease.append(dict(source=uid[-6:], method=arm, draw=draw, final_rating=rating))
        report[cohort] = dict(requests=counters["grade_requests"], tasks=len({k[0] for k in seen}),
                              lease_records=sorted(lease,key=lambda r:(r["source"],r["method"],r["draw"])))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_root",type=Path)
    print(json.dumps(trace(parser.parse_args().run_root),indent=2))
