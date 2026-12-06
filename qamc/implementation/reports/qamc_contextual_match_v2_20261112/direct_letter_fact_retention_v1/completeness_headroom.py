"""Bound recoverable completeness on the exposed correspondence roster."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from replay import BASE

ANCHOR = "GEPA_SELECTED_BOUNDS"

def audit(repo):
    roster = json.loads((repo / "runs" / BASE / "gate_packet_writer_transfer_v1/private/FROZEN.json").read_bytes())["cards"]
    rows = json.loads((repo / "reports" / BASE / "paper_baseline_validation_156_v1/RESULT_ROWS.json").read_bytes())
    by_task = defaultdict(dict)
    for row in rows:
        if row["uid"] in roster:
            arms = by_task[row["uid"]]
            assert row["method"] not in arms
            arms[row["method"]] = row
    assert set(by_task) == set(roster) and len(roster) == 31
    tasks = []
    anchor_points = protected_points = loose_points = 0
    missing = Counter()
    for arms in by_task.values():
        anchor = arms[ANCHOR]["score"]
        assert anchor["native_status"] == "OK"
        before = anchor["task_completeness"]
        anchor_points += before
        winners = []
        best = best_any = before
        for name, row in arms.items():
            s = row["score"]
            if row["actor_status"] != "OK" or not s or s.get("native_status") != "OK":
                missing[name] += 1
                continue
            for key in ("aar_denominator", "mr_denominator"):
                assert s[key] == anchor[key]
            after = s["task_completeness"]
            best_any = max(best_any, after)
            if s["aar_numerator"] >= anchor["aar_numerator"] and s["mr_numerator"] <= anchor["mr_numerator"]:
                best = max(best, after)
                if after > before:
                    winners.append([name, after])
        protected_points += best
        loose_points += best_any
        if before < 5:
            query = json.loads(arms[ANCHOR]["actor_request"]["messages"][-1]["content"])["query"]
            tasks.append(dict(purpose=query.split("following purpose: ")[1].split("\n")[0],
                              anchor=before, observed_best=best_any, protected_best=best, improvements=sorted(winners)))
    return dict(letters=len(roster), baseline=anchor_points, observed_ceiling=loose_points,
                preference_protected_ceiling=protected_points, unknown_by_arm=dict(missing),
                deficits=sorted(tasks, key=lambda row: row["purpose"]))

if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
