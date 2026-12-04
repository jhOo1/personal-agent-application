"""Compare terminal request hashes and cold calls for every development assignment."""
import json
from collections import Counter, defaultdict
from deployment_cost import measure
from replay import HERE, read
from serve_scheduled import generate

baseline, candidate = {}, {}
old_stages, new_stages = {}, {}
old = measure(terminal=baseline, upstream=old_stages)
assert old["total_calls"] == read(HERE/"DEPLOYMENT_COST.json")["total_calls"]
new = measure(generate, candidate, new_stages)
assert candidate == baseline and len(candidate) == 216
assert new_stages.keys() <= old_stages.keys()
assert len(new_stages) + len(candidate) == sum(new["total_calls"].values())
assert len(old_stages) + len(baseline) == sum(old["total_calls"].values())
assert all(old_stages[k] == v for k,v in new_stages.items())
saved = defaultdict(Counter)
for key in old_stages.keys() - new_stages.keys():
    domain, _, usage = old_stages[key]
    cell = saved[domain]
    cell[key[1]+"_calls"] += 1
    if usage is None or usage.get("total_tokens") is None:
        cell["unknown_usage"] += 1
    else:
        for field in ("prompt_tokens","completion_tokens","total_tokens"):
            cell[field] += usage[field]
print(json.dumps({"identical_final_requests":len(candidate),"previous_calls":old["total_calls"],
                  "omitted_receipts":saved, "retained_upstream_requests":len(new_stages), "scheduled":new}, indent=2, sort_keys=True))
