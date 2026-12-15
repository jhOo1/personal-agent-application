"""Reconstruct a task-only writer request without reading any personal records."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from pathlib import Path
import os

import unified as u
from panel import partition
from paired_jobs import b, wire, base, VERSION, validated, local_client
from confirmation_results import require


def task_only(cache, key, task):
    reader = u.checks.LocalReferences(cache, key)
    plan = validated(reader, f"{VERSION}/{key}/Plan", "Plan", wire(base.PLAN, task, 4096),
                     partial(base.plan, task))
    return wire(base.WRITE, base.project(task, plan, [], set()), 8192)


def classify(cache, key, task, records):
    prompt, view = u.general(cache, key, task, records)
    request = wire(prompt, view, 8192)
    require(request == wire(*u.checks.replay_input(cache, key, task, records), 8192),
            "Routing and recorded policy diverged")
    if b.fill.sha(request) == b.fill.sha(task_only(cache, key, task)):
        return "task"
    if not any(d["evidence"] for d in view["decisions"]):
        return "instruction"
    return "records"


def collect(root, out, assets):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(root / "token-cache")
    cache = local_client(out)
    modes = {}
    for key, task, history, _ in u.checks.authority.assignments(root, assets):
        if key.startswith("rp/"):
            continue
        label = key.split("/")[-1]
        require(label not in modes, "Duplicate slot")
        modes[label] = classify(cache, key, task, history)
    cards = partition(root)[0]
    for i, c in cards.items():
        if u.branch(c["task"], c["sources"]) != "keep":
            continue
        route = u.route(c["task"])
        kind = "template" if route == "reusable" else "commission"
        require(kind == "template" or u.correspondence(c["query"]), "Unknown fallback")
        for k in u.checks.authority.selected.prior.draws(c):
            label = f"{i:03d}-{k}"
            require(label not in modes, "Ambiguous route")
            modes[label] = kind
    require(len(modes) == 1300, "Incomplete panel")
    return dict(sorted(modes.items()))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    modes = collect(args.root.resolve(), args.out, args.assets)
    print(b.fill.sha(modes), Counter(modes.values()))
    if args.save:
        b.fill.save(args.save, modes)
