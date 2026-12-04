"""Replay the cost and writer inputs if a benchmark batch shares exact task-only plans."""
from collections import Counter
import json
import deployment_cost
from unittest.mock import patch
from deployment_cost import measure
from qamc.common import sha
from replay import HERE, read
from serve_scheduled import generate
from batch_plans import batch_generator

baseline, upstream = {}, {}
plan_records = {}
def trace_origin(task, sources, request):
    def call(stage, wire):
        if stage != "ExtensionPlan":
            return request(stage, wire)
        paths = []
        def observed(path):
            if path.name == "record.json":
                paths.append(path.resolve())
            return read(path)
        with patch.object(deployment_cost, "read", observed):
            receipt = request(stage, wire)
        assert len(paths) == 1
        plan_records.setdefault(sha(wire), []).append((paths[0], sha(receipt)))
        return receipt
    return generate(task, sources, call)

old = measure(trace_origin, baseline, upstream)
assert json.loads(json.dumps(old)) == read(HERE / "SCHEDULED_REPLAY.json")["scheduled"]
after, retained = {}, {}
new = measure(batch_generator(), after, retained)
assert baseline.keys() == after.keys() and len(after) == 216
omitted = set(upstream) - set(retained)
assert all(tag == "ExtensionPlan" for _, tag in omitted)
assert all(upstream[k] == v for k, v in retained.items())
counts = {}
for uid, tag in omitted:
    domain, _, usage = upstream[uid,tag]
    d = counts.setdefault(domain,Counter())
    d["omitted_plans"] += 1
    d["changed_writer_inputs"] += int(after[uid] != baseline[uid])
    if usage and usage.get("total_tokens") is not None:
        d["omitted_reported_tokens"] += usage["total_tokens"]
    else:
        d["missing_usage"] += 1
assert all(after[k] == v for k,v in baseline.items() if (k,"ExtensionPlan") not in omitted)
print(json.dumps(dict(previous_calls=old["total_calls"],batch_calls=new["total_calls"],
    available_plans=sum((stage=="ExtensionPlan") for _,stage in upstream),distinct_plan_wires=len(plan_records),
    original_distinct_record_paths=len({p for records in plan_records.values() for p,_ in records}),
    repeated_wires_with_different_replies=sum(len({reply for _,reply in records})>1 for records in plan_records.values()),
    by_domain=counts,identical_terminal=sum(baseline[k]==v for k,v in after.items())),indent=2,sort_keys=True))
