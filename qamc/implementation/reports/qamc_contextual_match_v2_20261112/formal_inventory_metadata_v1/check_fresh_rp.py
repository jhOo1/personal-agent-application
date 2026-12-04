"""Exercise the comparator using only the old 16-task development ledger."""
from collections import Counter
import json
from pathlib import Path
import sys

from fresh_rp import generate

def audit(folder):
    tasks = json.loads((folder / "PUBLIC_TASKS.json").read_bytes())
    rows = json.loads((folder / "RESULT_ROWS.json").read_bytes())
    assert len(tasks)==16 and all("/reserve_dev_v1/" in u for u in tasks)
    counts = Counter()
    for row in rows:
        if row["method"]!="RPR_PAPER_FULL":
            continue
        card = tasks[row["uid"]]
        task = dict(query=card["query"],current_context=card["current_context"],facts=card["fixed_facts"])
        def replay(stage, wire):
            expected=row["requests"][stage]
            counts[stage+("_equal" if wire==expected else "_changed")] += 1
            if wire!=expected:
                assert stage=="Actor"
                old=json.loads(expected["messages"][-1]["content"])
                new=json.loads(wire["messages"][-1]["content"])
                assert old.pop("preference_use_policy")!=new.pop("preference_use_policy") and old==new
                assert dict(wire,messages=expected["messages"])==expected and wire["messages"][:-1]==expected["messages"][:-1]
                return dict(status="DIFFERENT_TIE_DRAW",answer=None)
            return dict(status=row["statuses"][stage],answer=row["generation"].get(stage))
        result=generate(task,card["memories"],replay)
        counts["terminal_"+result["status"]]+=1
    return dict(counts)


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
