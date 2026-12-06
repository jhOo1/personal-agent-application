"""All-assigned cold correspondence comparison with frozen development inputs."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import sys

from qamc.common import sha


def read(path):
    return json.loads(path.read_bytes())


def state(row):
    if not row.get("answer"):
        return "absent"
    assert row["actor_status"] == "OK"
    score = row["score"]
    if score is None:
        return "?"
    return str(int(score["aar_numerator"] == score["aar_denominator"] and
                   score["mr_numerator"] == 0 and score["task_completeness"] == 5))


def compare(root):
    name = "qamc_contextual_match_v2_20261112"
    reports = root / "reports" / name
    plan = read(root / "runs" / name / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    assert sha(plan) == read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases = plan["cases"]
    assert len(cases) == 48 and not any(c["independent_confirmation"] for c in cases)
    methods = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")
    def index(folder, method):
        rows = [r for r in read(reports/folder/"RESULT_ROWS.json") if r["benchmark"] == "benchpres" and r["method"] == method]
        assert len(rows) == len({r["uid"] for r in rows}) == 48
        return {r["uid"]:r for r in rows}
    gate, external = index("paper_baseline_validation_156_v1", methods[0]), index("benchpres_matched_paper_v1", methods[1])
    by_profile = defaultdict(list)
    for c in cases:
        uid = c["uid"]
        rows = [gate[uid], external[uid]]
        for m, row in zip(methods, rows):
            jobs = [j for j in plan["generation"].values() if j["unit"]["method"] == m and j["unit"]["root_id"] == uid]
            if row.get("answer"):
                assert len(jobs) == 3 and all(sha(dict(j["request"], temperature=0)) == row["actor_request_sha256"] for j in jobs)
        by_profile[c["analysis_group_id"]].append(tuple(map(state,rows)))
    pairs = Counter("/".join(p) for rows in by_profile.values() for p in rows)
    def limits(s):
        return (int(s=="1"), int(s in ("1","?")))
    groups = []
    for rows in by_profile.values():
        lo = sum(limits(g)[0]-limits(e)[1] for g,e in rows)
        hi = sum(limits(g)[1]-limits(e)[0] for g,e in rows)
        groups.append((lo,hi,len(rows)))
    low, high = [sum(g[i] for g in groups) for i in (0,1)]
    return dict(gate_external_pairs=pairs, profiles=len(groups), net_joint_pass_bounds=[low,high],
                leave_one_profile_envelope=[min(low-g[0] for g in groups),max(high-g[1] for g in groups)],
                equal_profile_rate_bounds=[str(sum(Fraction(g[i],g[2]) for g in groups)/len(groups)) for i in (0,1)])


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])),sort_keys=True,indent=2))
