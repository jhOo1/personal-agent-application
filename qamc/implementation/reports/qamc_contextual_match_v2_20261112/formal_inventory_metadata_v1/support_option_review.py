"""Blindly review each fixed option answer and an unchanged control under the same history."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json

from astra_crossed_support import MODEL, PROMPT, valid, review
from support_option_recoveries import reconstruct, read


def run(root, dispatch):
    _, jobs = reconstruct(root)
    drafts = read(root / "optional_action_trial_v1/private/drafts.json")
    ids = sorted({uid for uid,_ in jobs})
    for uid in ids:
        jobs[uid,"anchor"] = dict(jobs[uid,"task"],answer=drafts[uid])
    dest = root / "support_option_action_review_v1"
    paths = {k:dest / str(i) for i,k in enumerate(sorted(jobs))}
    if dispatch:
        dest.mkdir(mode=0o700, exist_ok=False)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda k:review(jobs[k],paths[k],PROMPT,valid), sorted(jobs)))
    counts = Counter()
    for k,path in paths.items():
        request = read(path/"request.json")
        assert request["model"] == MODEL and request["messages"][0]["content"] == PROMPT
        assert json.loads(request["messages"][1]["content"]) == jobs[k]
        receipt = read(path/"receipt.json")
        verdict = "missing"
        if receipt["status"] == "valid":
            rating = read(path/"rating.json")
            assert receipt["returned_model"] == MODEL and valid(rating,jobs[k])
            verdict = rating["verdict"]
        counts[k[1]+"/"+verdict] += 1
        counts["usage_missing"] += receipt.get("usage") is None
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--dispatch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.root,args.dispatch),indent=2,sort_keys=True))
