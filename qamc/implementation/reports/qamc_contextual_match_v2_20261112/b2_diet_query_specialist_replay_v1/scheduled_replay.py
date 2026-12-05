"""Compare terminal request hashes and cold calls for every development assignment."""
import json
from collections import Counter, defaultdict
from deployment_cost import measure
from replay import HERE, ROOT, read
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
def request_profiles(stages, terminal):
    profiles = {uid: [wire_hash] for uid, (_, wire_hash) in terminal.items()}
    for (uid, _), (_, wire_hash, _) in stages.items():
        profiles[uid].append(wire_hash)
    return profiles


original = request_profiles(old_stages, baseline)
scheduled = request_profiles(new_stages, candidate)
cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
reductions = defaultdict(Counter)
duplicates = defaultdict(Counter)
for uid, previous in original.items():
    domain = cards[uid]["domain"]
    current = scheduled[uid]
    reductions[domain][len(previous) - len(current)] += 1
    for name, profile in (("original", previous), ("scheduled", current)):
        duplicates[domain][name] += len(profile) - len(set(profile))
assert sum(n * freq for counts in reductions.values() for n, freq in counts.items()) == len(old_stages) - len(new_stages)
print(json.dumps({"per_task_calls_saved":reductions, "within_task_repeated_payloads":duplicates, "identical_final_requests":len(candidate),"previous_calls":old["total_calls"],
                  "omitted_receipts":saved, "retained_upstream_requests":len(new_stages), "scheduled":new}, indent=2, sort_keys=True))
