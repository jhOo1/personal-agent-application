"""Count behavior-review leads within the already exposed scorer bridge."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / "rpe_behavior_evidence_bridge_v2" / "private" / "SETTLED.json"


def audit(rows):
    counts = Counter()
    leads = []
    assert len(rows) == 96 and len({r["group"] for r in rows}) == 44
    for row in rows:
        if row["route"] != "RPR_PAPER_FULL" or "C" not in row["labels"]:
            continue
        counts["allocated_tasks"] += 1
        review = row["outcomes"].get("IPE_C")
        if review is None:
            counts["missing_review"] += 1
            continue
        counts["reviewed_tasks"] += 1
        if len(review["effects"]) != len(row["labels"]):
            raise ValueError("Unaligned behavior evidence")
        effects = [effect for label,effect in zip(row["labels"],review["effects"]) if label=="C"]
        counts.update(f"C/{effect}" for effect in effects)
        if any(effect != "R" for effect in effects):
            leads.append(dict(uid=row["uid"],group=row["group"],effect=effects,
                              positions=len(row["labels"]), detail=row["old_grades"]["IPE_C"],
                              figure14=row["figure"]["IPE_C"]["matched"]))
    return dict(counts=counts,nominees=len(leads),nominee_groups=len({r["group"] for r in leads}),
                diagnostic_only=True,new_requests=0,leads=leads)


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(RUN.read_bytes())["rows"]),indent=2,sort_keys=True))
