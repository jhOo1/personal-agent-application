"""Verify and summarize the prespecified candidate decision from anonymous rows."""
import json
from collections import Counter
from pathlib import Path

def summarize(data):
    rows=data["rows"]
    assert len(rows)==21
    paired=[r for r in rows if r["control"] is not None and r["candidate"] is not None]
    counts=Counter(row["delivery"] for row in rows)
    assert set(counts) <= {"control","candidate","tie","disagree","missing"}
    unresolved=counts["disagree"]+counts["missing"]
    control=sum(r["control"] for r in paired)
    candidate=sum(r["candidate"] for r in paired)
    low=high=0
    for row in rows:
        size=row["positions"]
        x,y=row["candidate"],row["control"]
        assert all(v is None or 0<=v<=size for v in (x,y))
        low+=(0 if x is None else x)-(size if y is None else y)
        high+=(size if x is None else x)-(0 if y is None else y)
    return dict(assigned=len(rows),delivery=dict(counts),paired_match_tasks=len(paired),
                paired_positions=sum(r["positions"] for r in paired),control_match=control,candidate_match=candidate,
                all_assigned_match_delta_bounds=[low,high],
                eligible_for_wider_testing=bool(paired) and counts["candidate"]>counts["control"]+unresolved and candidate>=control)

if __name__=="__main__":
    here=Path(__file__).resolve().parent
    print(json.dumps(summarize(json.loads((here/"EXECUTION_ROWS.json").read_bytes())),indent=2))
