"""Read-only, matched-message Qwen scores for the locked four-way judge panel."""
from collections import Counter
from pathlib import Path
import json
import os
import sys
import compare as trace

HERE = Path(__file__).resolve().parent
pin = trace.READ(trace.ROOT/HERE.name/"private/FROZEN.json")
expected = trace.READ(HERE/"COUNTS.json")["score_blind_pilot"]
assert pin["pilot"] == expected
positions = pin["positions"]
assert trace.sha(sorted(positions)) == expected["roster_sha256"]
source = trace.READ(trace.ROOT/"b2_direct_packet_v1/private/FROZEN.json")
ids = {u for u,c in source["cards"].items() if c["domain"]=="RPEval"}
assert positions.keys() <= ids
arms = ("specialist","grounded","empty","rp")
jobs = {(u,a):dict(pin["requests"][h],model="qwen3.8-flash") for u,a,h in pin["rows"]}
assert all(trace.sha(pin["requests"][h])==h for _,_,h in pin["rows"])
assert set(jobs) == {(u,a) for u in positions for a in arms}
service = source["service"]
hits, gaps = trace.search_receipts(jobs,service,ids)
# The standard scanner excludes its own compare study. Inspect that known development
# archive as well so an absent first draw cannot be replaced silently by a later draw.
for path in (trace.ROOT/"b2_fixed_answer_siblings_v1"/"Figure14Judge"/"visible").glob("*/record.json"):
    r=trace.READ(path)
    h=r["request_sha256"]
    if r["unit"]["root_id"] in ids and r["reference_config_sha256"]==service and h in {trace.sha(w) for w in jobs.values()}:
        hits[h].append({"time":r["started_unix"],"path":str(path.relative_to(trace.REPO))})
for records in hits.values():
    records.sort(key=lambda v:(v["time"],v["path"]))
missing_jobs={(u,a):wire for (u,a),wire in jobs.items() if trace.sha(wire) not in hits}
def evaluate(order, allowed=None):
    scores={}
    missing=Counter()
    for (u,a),wire in jobs.items():
        if allowed is not None and u not in allowed:
            continue
        available=hits.get(trace.sha(wire))
        if not available:
            missing["no_receipt"]+=1
            continue
        status,reply=trace.receipt(trace.REPO/available[order]["path"],wire,service,ids)
        grade=trace.rpe_score({"status":status,"answer":reply},{"positions":positions[u]},"Figure14Judge")
        if grade["status"]!="OK":
            missing[grade["status"]]+=1
            continue
        assert grade["positions"]==positions[u]
        scores[u,a]=grade["matched"]
    common=[u for u in sorted(positions) if all((u,a) in scores for a in arms)]
    def table(us):
        return {a:{"match":sum(scores[u,a] for u in us),"exact":sum(scores[u,a]==positions[u] for u in us)} for a in arms}
    if os.getenv("QAMC_SHOW_DEV_DIFF") and allowed is None:
        for u in common:
            if scores[u,"specialist"]!=scores[u,"empty"]:
                print(u, source["cards"][u]["stratum"], positions[u],
                      scores[u,"specialist"],scores[u,"empty"],file=sys.stderr)
    slices={}
    for name in sorted({source["cards"][u]["stratum"] for u in common}):
        us=[u for u in common if source["cards"][u]["stratum"]==name]
        slices[name]={"tasks":len(us),"positions":sum(positions[u] for u in us),"scores":table(us)}
    deltas={}
    for a in arms[1:]:
        diff=[scores[u,"specialist"]-scores[u,a] for u in common]
        deltas[a]={"wins":sum(v>0 for v in diff),"ties":diff.count(0),"losses":sum(v<0 for v in diff),
                   "net_after_omitting_one_source":[sum(diff)-max(diff),sum(diff)-min(diff)]}
    same_answer={}
    for a in arms[1:]:
        equal=[u for u in common if jobs[u,"specialist"]==jobs[u,a]]
        changed=[u for u in common if u not in equal]
        assert all(scores[u,"specialist"]==scores[u,a] for u in equal)
        same_answer[a]={"identical":len(equal),"different":len(changed),
                        "different_positions":sum(positions[u] for u in changed),
                        "different_matched":[sum(scores[u,arm] for u in changed) for arm in ("specialist",a)]}
    return {"identical_answer_control":same_answer,"missing":missing,"tasks":len(common),"positions":sum(positions[u] for u in common),
            "scores":table(common),"strata":slices,"specialist_paired":deltas}
print(json.dumps({"allocated":len(positions),"allocated_positions":sum(positions.values()),"logical":len(jobs),
                  "distinct":len(set(trace.sha(w) for w in jobs.values())),"verified_distinct":len(hits),
                  "multiple_receipts":sum(len(v)>1 for v in hits.values()),"earliest":evaluate(0),
                  "latest_sensitivity":evaluate(-1),"index_gaps":gaps,"new_requests":0},indent=2))
