"""Validate assigned writer ownership, compare equal-input draws, and count physical cost."""
from collections import Counter, defaultdict
import json
from pathlib import Path

here = Path(__file__).resolve().parent
base = here.parents[2]/"runs"/here.parent.name
origin = base/"qamc_p_fixed_writer_history_v1"
recovery = base/(origin.name+"_independent")

def read(path):
    return json.loads(path.read_bytes())

cost, states, unknown_usage = Counter(), Counter(), Counter()
written = defaultdict(dict)
empty = defaultdict(list)
for run in (origin,recovery):
    for path in run.glob("*/visible/*/record.json"):
        r = read(path)
        stage = r["unit"]["stage"].split("_independent_")[0]
        uid, arm = r["unit"]["root_id"], r["unit"]["method"]
        state = r["status"]
        assert state != "PENDING_DELIVERY_UNKNOWN"
        states[stage+"/"+state]+=1
        n = (r.get("usage") or {}).get("total_tokens")
        if n is None:
            unknown_usage[stage]+=1
        else:
            cost[stage]+=n
        if stage != "Writer":
            continue
        assert arm not in written[uid]
        written[uid][arm]=state
        if arm=="EMPTY":
            answer = read(path.with_name("response.json"))["answer"] if state=="OK" else None
            empty[r["request_sha256"]].append(answer)
assert len(written)==58 and all(set(r)=={"KEEP","EMPTY"} for r in written.values())
assert len(empty)==28
registered=read(recovery/"private/SETTLED.json")
assert registered["writers"]==written
repeated=[v for v in empty.values() if len(v)>1]
print(json.dumps(dict(
    physical_states=states, reported_tokens=cost, unknown_usage=unknown_usage,
    physical_writer_tasks=len(written), equal_empty_input_groups=len(empty),
    repeated_empty_input_groups=len(repeated),
    groups_with_multiple_distinct_successful_empty_answers=sum(len({s for s in v if s is not None})>1 for v in repeated),
    original_physical_grades_used=registered["reuse"]),indent=2))
