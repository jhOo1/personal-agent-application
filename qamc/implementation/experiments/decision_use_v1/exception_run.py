"""Confirmed comparison on question strings outside both earlier advice panels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import os
import json

import frontier_run as prior
from paired_jobs import b, options, run_jobs, FINGERPRINT, wire
from qamc import source_exception as policy
from confirmation_results import require
from soft_recovery import retry_writer

NAME = "exception-confirm-v1"
ARMS = ("v41", "single", "any_source", "fixed_one", "one_record", "plan")
LOCK = b.fill.sha([prior.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (policy.__file__, __file__)]])


def cases(assets):
    earlier = prior.advice.cases(assets)
    extension = prior.sample.assignments(assets)
    used = {t["query"] for t, _, _ in earlier.values()} | {t["query"] for _, t, _, _ in extension.values()}
    items = list(prior.sample.advice_cases(assets / "rp.zip"))
    remaining = [z for z in items if z[1]["query"] not in used]
    questions = sorted({t["query"] for _, t, _, _ in remaining})
    require(len(used) == 68 and len(remaining) == 334 and len(questions) == 117, "Sample drift")
    pairs = defaultdict(list)
    for label, task, sources, ref in remaining:
        pairs[b.fill.sha([task["query"],ref["persona"]])].append(label)
    require(len(pairs) == 167 and all(len(p) == 2 and {l.split("-")[0] for l in p}
            == {"explicit", "implicit"} for p in pairs.values()), "Incomplete pairing")
    ids = {l: j for j,p in enumerate(pairs.values()) for l in p}
    return {l: (questions.index(t["query"]),ids[l],t,s,r)
            for l,t,s,r in sorted(remaining, key=lambda row:b.fill.sha([NAME,row[0]]))}


def roster(data):
    return {l: [q, pid, len(s)] for l,(q,pid,_,s,_) in data.items()}


class Fresh:
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, request):
        return self.client.ask(NAME + "/" + slot, stage, request)


def compare(client, label, case, assets):
    q, pid, task, history, ref = case
    c = Fresh(client)
    answer, meta = prior.advice.control(c, label, task, history)
    action = meta["action"]
    require(action in policy.EMPTY | {"SPECIALIST_COMPACT","NATIVE_OPEN","KEEP"}, "Unknown route")
    drafts, routes = {"base": answer}, dict.fromkeys(ARMS, "base")
    n = 0
    if policy.denied(action):
        _, packet, _ = prior.support.compile_policy(c, label, task, history)
        n = len(policy.sources(packet))
        views = policy.alternatives(action, packet, history)
        for a in sorted(views, key=lambda k:b.fill.sha([label, k])):
            if views[a] is None:
                continue
            req = wire(*prior.support.action.writer(views[a], "use"), 8192)
            h = routes[a] = b.fill.sha(req)
            if h not in drafts:
                drafts[h] = retry_writer(c, label + "/write", "Write-exclusion", req)
    # Never use the incumbent's output text or scores to decide whether to intervene.
    scores = {k: prior.advice.grade(ref, ans, assets, c) for k,ans in drafts.items()}
    require(all(None not in m.values() for m in scores.values()), "Missing grade")
    return dict(action=action, used=n, groups={a:list(drafts).index(routes[a]) for a in ARMS},
                answers={a:b.fill.sha(drafts[routes[a]]) for a in ARMS}, scores={a:scores[routes[a]] for a in ARMS})


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    data = cases(args.assets)
    jobs = {label:b.fill.sha([LOCK,label,row]) for label,row in data.items()}
    print(LOCK, b.fill.sha(roster(data)), len(data), "inputs",
          sum(len(x[3]) for x in data.values()), "positions", flush=True)
    run_jobs(args, NAME, jobs, lambda c,l:compare(c, l, data[l], args.assets))
    if args.live or args.replay:
        rows = []
        for label, (q, pid, _, history, _) in data.items():
            r = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(r["input"] == jobs[label] and r["policy"] == FINGERPRINT, "Unmatched input")
            rows.append(dict(label=label,question=q,pair=pid,positions=len(history),
                             denied=policy.denied(r["action"]),used=r["used"],groups=r["groups"],
                             scores=r["scores"]))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, rows=rows))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
