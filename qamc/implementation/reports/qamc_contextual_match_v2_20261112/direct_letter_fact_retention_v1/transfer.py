"""Fixed rule from replay.py applied to a different archived candidate writer."""
from collections import Counter
import json
from pathlib import Path
import sys

from replay import BASE, choose

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "selectivity_withdrawal_v1"))
from summarize import metrics, read


def transfer(repo):
    old = {r["uid"]: r for r in read(repo / "reports" / BASE / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
           if r["method"] == "GEPA_SELECTED_BOUNDS"}
    new = [r for r in read(repo / "runs" / BASE / "selectivity_withdrawal_v1/private/SETTLED.json")["rows"]
           if r["method"] == "WITHDRAW"]
    assert len({r["uid"] for r in new}) == len(new) == 31
    totals = {m: Counter() for m in ("gate", "withdrawal", "guarded")}
    common = {m: Counter() for m in totals}
    selected = 0
    for row in new:
        gate = old[row["uid"]]
        evidence = "\n".join(m["content"] for m in gate["actor_request"]["messages"] if m["role"] == "user")
        take = bool(row.get("answer")) and choose(evidence, gate["answer"], row["answer"])
        selected += take
        a, b = metrics(gate), metrics(row)
        for arm, grade in zip(totals, (a,b,b if take else a)):
            if grade is not None:
                counts = dict(zip(("applicable","applicable_total","misuse","inappropriate_total","completeness","joint"), grade))
                totals[arm].update(counts, tasks=1)
                if a is not None and b is not None:
                    common[arm].update(counts, tasks=1)
    return dict(assigned=len(new), selected_withdrawal=selected, common=common,
                all_available=totals, joint_bounds={m:[t["joint"],t["joint"]+len(new)-t["tasks"]] for m,t in totals.items()})


if __name__ == "__main__":
    print(json.dumps(transfer(Path(sys.argv[1])), indent=2))
