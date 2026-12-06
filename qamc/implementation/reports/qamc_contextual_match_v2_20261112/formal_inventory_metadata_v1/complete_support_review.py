"""Complete previously uncovered primary-review cells without replacing valid or failed receipts."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json

from astra_crossed_support import MODEL, PROMPT, review, valid
from frozen_support_action import read, replay


def run(root, dispatch):
    jobs = {}
    original = replay(root, uncovered=jobs)
    assert len(jobs) == 6 and original["support_then_ignore"]["uncovered/uncovered"] == 3
    dest = root/"complete_support_review_v1"
    paths = {key:dest/str(i) for i,key in enumerate(sorted(jobs))}
    def signature(payload):
        return json.dumps(payload, sort_keys=True,ensure_ascii=False)
    used = {}
    for folder in ("support_option_action_review_v1","memadapter_crossed_support_v1"):
        for path in sorted((root/folder).glob("*/request.json")):
            req = read(path)
            if req["model"] == MODEL and req["messages"][0]["content"] == PROMPT:
                used.setdefault(signature(json.loads(req["messages"][1]["content"])),path.parent)
    fresh = []
    for key,payload in jobs.items():
        prior = used.get(signature(payload))
        if prior is None:
            fresh.append(key)
        else:
            paths[key] = prior
    if dispatch and fresh:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda key:review(jobs[key],paths[key],PROMPT,valid),fresh))
    votes = {}
    usage_missing = 0
    for key,path in paths.items():
        req,rec = read(path/"request.json"),read(path/"receipt.json")
        assert req["model"] == MODEL and req["messages"][0]["content"] == PROMPT
        assert json.loads(req["messages"][1]["content"]) == jobs[key]
        votes[key] = "missing"
        if rec["status"] == "valid":
            obj = read(path/"rating.json")
            assert rec["returned_model"] == MODEL and valid(obj,jobs[key])
            votes[key] = obj["verdict"]
        if key in fresh:
            usage_missing += rec.get("usage") is None
    counts = Counter(original["support_then_ignore"])
    del counts["uncovered/uncovered"]
    for f,side in jobs:
        if side == "support":
            counts[votes[f,"support"]+"/"+votes[f,"ignore"]] += 1
    assert sum(counts.values()) == 14
    return dict(new_requests=len(fresh),reused=len(jobs)-len(fresh),new_usage_missing=usage_missing,
                support_then_ignore=counts)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--dispatch",action="store_true")
    args = p.parse_args()
    print(json.dumps(run(args.root,args.dispatch),indent=2,sort_keys=True))
