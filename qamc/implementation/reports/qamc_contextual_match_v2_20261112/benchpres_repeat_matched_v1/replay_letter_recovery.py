"""Read only the frozen development case indices. Verify requests before scoring."""
import json
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
from deployed_joint import read, state
from qamc.common import sha
from serve_letter_recovery import generate


def replay(root):
    name = "qamc_contextual_match_v2_20261112"
    reports = root / "reports" / name
    plan = read(root / "runs" / name / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    assert sha(plan) == read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases = plan["cases"]
    assert len(cases) == 48 and not any(c["independent_confirmation"] for c in cases)
    def rows(folder, method):
        return {r["uid"]: r for r in read(reports/folder/"RESULT_ROWS.json")
                if r["benchmark"] == "benchpres" and r["method"] == method}
    gate = rows("paper_baseline_validation_156_v1", "GEPA_SELECTED_BOUNDS")
    direct = rows("benchpres_matched_paper_v1", "PAPER_SELECTIVITY")
    files = {Path(c["source_file"]).name for c in cases}
    assert len(files) == 1
    prompts = pq.read_table(root/"literature/bace_20261105"/files.pop(), columns=["prompt"]).column(0).take([c["row_index"] for c in cases])
    flows, results = Counter(), Counter()
    for c, prompt in zip(cases, prompts):
        uid = c["uid"]
        g, d = gate[uid], direct[uid]
        stages = []
        used = []
        def archived(stage, wire):
            stages.append(stage)
            if stage == "Selector":
                if not g.get("selector_request"):
                    return dict(status="UNVERIFIABLE", answer=None)
                assert wire == g["selector_request"]
                return dict(status="OK" if g.get("selector_answer") else "FAILED", answer=g.get("selector_answer"))
            assert stages == ["Selector", "Actor"]
            if wire == g.get("actor_request"):
                row = g
            else:
                assert not g.get("actor_request") and g.get("selector_answer")
                jobs = [j for j in plan["generation"].values()
                        if j["unit"]["root_id"] == uid and j["unit"]["method"] == "PAPER_SELECTIVITY"]
                assert len(jobs) == 3 and all(dict(j["request"], temperature=0) == wire for j in jobs)
                row = d
            assert sha(wire) == row["actor_request_sha256"]
            used.append(row)
            return dict(status=row["actor_status"], answer=row["answer"])
        result = generate(prompt.as_py(), archived)
        if used:
            assert result["answer"] == used[0]["answer"]
            flows["original" if used[0] is g else "direct"] += 1
        else:
            assert not result.get("answer") and stages == ["Selector"]
            flows[result["status"]] += 1
        results[state(g) + "/" + (state(used[0]) if used else "absent")] += 1
    return dict(flow=flows, primary_candidate_joint=results)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
