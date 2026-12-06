"""Reconstruct the complete two-stage intervention and summarize actual service receipts."""
from collections import Counter
import json
from pathlib import Path
import sys

from audit_admitted_plan import directly_parsed_scores, records
from evidence_planner import generate


def audit(root):
    run = root / "admitted_evidence_planner_v1"
    settled = json.loads((run/"private/SETTLED.json").read_bytes())
    old = root / "admitted_alternative_writer_v1"
    original = {r["unit"]["root_id"]: json.loads(p.with_name("request.json").read_bytes())
                for p, r in records(old, "Writer") if r["unit"]["method"] == "ordinary"}
    assert len(original) == 25
    from runpy import run_path
    compiler = run_path(str(root.parents[1]/"reports"/root.name/"b2_packet_state_policy_v1/runtime_core.py"))["task_plan"]
    cards = json.loads((root/"unified_development_panel_v1/private/FROZEN.json").read_bytes())["cards"]
    assert all(cards[u]["partition"] == "development" for u in original)
    expected = {}
    states = {}
    costs = Counter()
    arm_tokens = {}
    for stage in ("Planner", "Writer", "DetailedJudge", "Figure14Judge"):
        counts = Counter()
        for path, rec in records(run, stage):
            status = rec["status"]
            counts[status] += 1
            usage = (rec.get("usage") or {}).get("total_tokens")
            costs["known_tokens"] += usage or 0
            costs["unknown_usage"] += usage is None
            unit = rec["unit"]
            uid, arm = unit["root_id"], unit["method"]
            arm_cost = arm_tokens.setdefault(stage, {}).setdefault(arm, Counter())
            arm_cost["requests"] += 1
            arm_cost["known_tokens"] += usage or 0
            arm_cost["unknown_usage"] += usage is None
            wire = json.loads(path.with_name("request.json").read_bytes())
            if stage == "Planner":
                receipt = {"status": status}
                if status == "OK":
                    receipt.update(json.loads(path.with_name("response.json").read_bytes()))
                def exchange(stage, body):
                    if stage == "Planner":
                        assert body == wire
                        return receipt
                    assert stage == "Writer" and (uid, arm) not in expected
                    expected[uid, arm] = body
                    return {"status": "CAPTURED"}
                output = generate(original[uid], exchange, compiler, expose=arm == "scoped")
                assert output["writer"]["status"] == "CAPTURED"
            elif stage == "Writer":
                assert wire == expected.pop((uid, arm))
        assert sum(counts.values()) == settled["dispatch"][stage]["new_dispatch_slots"]
        states[stage] = counts
    assert not expected and sum(states["Planner"].values()) == sum(states["Writer"].values()) == 50
    bounds = {}
    anchor = {}
    for stage in ("DetailedJudge", "Figure14Judge"):
        scores = directly_parsed_scores(run, stage)
        prior = directly_parsed_scores(old, stage)
        joint = Counter()
        for uid in original:
            triplet = [prior.get((uid, "ordinary")), scores.get((uid, "ordinary")), scores.get((uid, "scoped"))]
            if None in triplet:
                continue
            assert len({pair[1] for pair in triplet}) == 1
            joint["tasks"] += 1
            joint["positions"] += triplet[0][1]
            for key, (hits, _) in zip(("archived_ordinary_draw","task_only_plan","admitted_plan"), triplet):
                joint[key] += hits
        anchor[stage] = joint
        low = high = known = 0
        for uid in original:
            n = len(cards[uid]["sources"])
            def interval(arm):
                pair = scores.get((uid, arm))
                if pair is None:
                    return (0, n)
                assert pair[1] == n
                return (pair[0], pair[0])
            a,b = interval("ordinary"),interval("scoped")
            low += b[0]-a[1]
            high += b[1]-a[0]
            known += a[0]==a[1] and b[0]==b[1]
        bounds[stage] = {"strict_json_common": known, "assigned_delta_interval": [low, high]}
    return dict(statuses=states, costs=costs, stages_by_arm=arm_tokens, direct_json_grades=bounds, prior_draw_common=anchor)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
