"""Separate the paired writer intervention budget from standalone deployment costs."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

from summarize import HERE, read


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()


def audit(repo):
    runs = repo/"runs"/HERE.parent.name
    dest = runs/HERE.name
    writers = defaultdict(dict)
    full_cost = defaultdict(Counter)
    for p in (dest/"Writer/visible").glob("*/record.json"):
        r = read(p)
        u,a = r["unit"]["root_id"],r["unit"]["method"]
        assert r["status"]=="OK" and digest(read(p.with_name("request.json")))==r["request_sha256"]
        assert a not in writers[u]
        writers[u][a] = r["usage"]["total_tokens"]
        full_cost[a].update({k:r["usage"][k] for k in ("prompt_tokens","completion_tokens","total_tokens")})
    assert len(writers)==31 and all(set(w)=={"WITHDRAW","FULL"} for w in writers.values())
    old = {r["uid"]:r for r in read(repo/"reports"/HERE.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
           if r["uid"] in writers and r["method"]=="GEPA_SELECTED_BOUNDS"}
    prep = defaultdict(set)
    for directory in ("paper_baseline_validation_156_v1","window_05_behavioral_probes_v1",
                      "window_05_behavioral_codec_v2","window_06_transfer_codec_v2"):
        for p in (runs/directory).glob("**/generation/execution/visible/*/record.json"):
            r = read(p)
            u = r["unit"]["root_id"]
            if u not in old or r["status"]!="OK" or not r.get("usage"):
                continue
            if digest(old[u]["selector_request"])!=r["request_sha256"]:
                continue
            if read(p.with_name("request.json"))==old[u]["selector_request"] and read(p.with_name("response.json"))["answer"]==old[u]["selector_answer"]:
                prep[u].add(r["usage"]["total_tokens"])
    totals = Counter()
    for u,w in writers.items():
        if len(prep[u]) != 1:
            continue
        cost, = prep[u]
        totals["tasks"] += 1
        totals["selector"] += cost
        for a in w:
            totals[a+"_writer"] += w[a]
            totals[a+"_with_selector"] += cost+w[a]
    return dict(all_writer_costs=dict(full_cost),verified_cold_costs=dict(totals))


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
