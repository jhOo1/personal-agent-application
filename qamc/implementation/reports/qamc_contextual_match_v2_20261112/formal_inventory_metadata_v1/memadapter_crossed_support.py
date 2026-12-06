"""Evaluate the released MemAdapter adaptation's fixed support-side deliveries on both histories."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json

from astra_crossed_support import MODEL, PROMPT, cells, review, valid
from frozen_support_action import read


def run(root, dispatch):
    forms = root/"support_cross_history_review_v1"
    base = dict(cells(forms))
    roster = read(forms/"original/coordinator_only.json")
    external = read(root/"b2_rpe_released_memadapter_v1/private/SETTLED.json")["rows"]
    rows = {r["uid"]:r for r in external}
    assert len(rows) == len(external) == 151 and len({r["method"] for r in external}) == 1
    dest = root/"memadapter_crossed_support_v1"
    jobs = {}
    totals = Counter()
    for r in roster:
        if r["arm"] != "RP":
            continue
        row = rows[r["original_uid"]]
        assert row["actor_status"] == "OK" and row["stratum"] == "B_only"
        assert sha256(row["answer"].encode()).hexdigest() == row["answer_sha256"]
        side = "support" if r["original_uid"] == r["history_uid"] else "ignore"
        jobs[r["family"],side] = dict(base[r["item"]], answer=row["answer"])
        if side == "support":
            a,b = (row["scores"][t] for t in ("DetailedJudge","Figure14Judge"))
            assert a["status"] == b["status"] == "OK" and a["match"]["positions"] == b["positions"]
            totals.update(positions=b["positions"], Detailed=a["match"]["matched"],Figure14=b["matched"])
    assert len(jobs) == 28
    for family,_ in jobs:
        a,b = jobs[family,"support"],jobs[family,"ignore"]
        assert a["answer"] == b["answer"] and a["task"] == b["task"] and a["history"] != b["history"]
    paths = {k:dest/str(i) for i,k in enumerate(sorted(jobs))}
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda k: review(jobs[k],paths[k],PROMPT,valid), sorted(jobs)))
    votes = {}
    missing_usage = 0
    for k,path in paths.items():
        req,rec = read(path/"request.json"),read(path/"receipt.json")
        assert req["model"] == MODEL and req["messages"][0]["content"] == PROMPT
        assert json.loads(req["messages"][1]["content"]) == jobs[k]
        votes[k] = "missing"
        if rec["status"] == "valid":
            obj = read(path/"rating.json")
            assert rec["returned_model"] == MODEL and valid(obj,jobs[k])
            votes[k] = obj["verdict"]
        missing_usage += rec.get("usage") is None
    rp = {}
    for row in roster:
        if row["arm"] == "RP":
            path = root/"astra_crossed_support_v1"/row["item"]
            payload = base[row["item"]]
            req,rec = read(path/"request.json"),read(path/"receipt.json")
            obj = read(path/"rating.json")
            assert req["model"] == rec["returned_model"] == MODEL and rec["status"] == "valid"
            assert req["messages"][0]["content"] == PROMPT and json.loads(req["messages"][1]["content"]) == payload
            assert valid(obj,payload)
            side = "support" if row["original_uid"] == row["history_uid"] else "ignore"
            rp[row["family"],side] = obj["verdict"]
    def joint(table,f):
        pair = (table[f,"support"],table[f,"ignore"])
        if "fail" in pair:
            return "fail"
        return "pass" if pair == ("pass","pass") else "unknown"
    compare = Counter(joint(rp,f)+"/"+joint(votes,f) for f,s in jobs if s == "support")
    return dict(rp_then_memadapter_joint=compare, whole_answer_match=totals, usage_missing=missing_usage,
                support_then_ignore=Counter(votes[f,"support"]+"/"+votes[f,"ignore"] for f,s in jobs if s=="support"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--dispatch",action="store_true")
    args = p.parse_args()
    print(json.dumps(run(args.root,args.dispatch),indent=2,sort_keys=True))
