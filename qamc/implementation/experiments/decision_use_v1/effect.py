"""Same-call writer experiment on personal requirements and views."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import authority as parent
from activation import compile_packet
from advice import grade
from confirmation_results import TRACKS, require
from local_scope_run import LocalReferences
from paired_jobs import b, run_jobs, ask, wire, options, local_client, validated, FINGERPRINT
from qamc import local_effect as policy

NAME = "local-effect-v1"
LOCK = b.fill.sha([parent.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                   for f in (policy.__file__, __file__)]])
ARMS = ("repeat", "generic", "omit", "local")


def prepare(args):
    require(parent.selected.VERSION == parent.PROTOCOL and parent.candidate.LOCK == parent.POLICY,
            "Parent drift")
    local = local_client(args.out)
    jobs, cases = {}, {}
    routes, affected = Counter(), Counter()
    for key, task, records, ref in parent.assignments(args.root.resolve(), args.assets):
        _, packet, _ = parent.candidate.compile_policy(local, key, task, records)
        prompt, view = parent.candidate.action.writer(packet, "use")
        track = "advice" if key.startswith("rp/") else ref["track"]
        routes[track] += 1
        if not any(parent.rule.edges(view)):
            continue
        _, active = compile_packet(LocalReferences(local, key), key, task, records)
        arms = policy.intervene(prompt, view, active)
        if not arms:
            continue
        require(set(arms) == set(ARMS), "Incomplete comparison")
        affected[track] += 1
        label = key.replace("/", "_") if key.startswith("rp/") else key.split("/")[-1]
        require(label not in jobs, "Duplicate ID")
        count = sum(policy.targets(e, active) for d in view["decisions"] for e in d["evidence"])
        cases[label] = active, count, arms, ref
        jobs[label] = b.fill.sha([LOCK, label, cases[label]])
    axes = (*TRACKS, "advice")
    require([routes[t] for t in axes] == [582, 570, 94, 52], "Unverified route")
    require([affected[t] for t in axes] == [34, 30, 5, 19], "Unverified intervention")
    print(LOCK, dict(affected), flush=True)
    return jobs, cases


def compare(client, label, case, assets):
    active, n, arms, ref = case
    answers = {}
    for arm in sorted(ARMS, key=lambda a: b.fill.sha([label, a])):
        req = wire(*arms[arm], 8192)
        answers[arm] = ask(client, f"{NAME}/{label}/writer", "Write-exclusion", req)
    scores = {}
    for arm, ans in answers.items():
        if label.startswith("rp_"):
            scores[arm] = grade(ref, ans, assets, client)
            require(None not in scores[arm].values(), "Incomplete advice")
        else:
            scores[arm] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, ans),
                                    lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
    return dict(activated=active, count=n, scores=scores, answers={k: b.fill.sha(v) for k, v in answers.items()})


def main(args):
    jobs, cases = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, label: compare(c, label, cases[label], args.assets))
    if args.replay or args.live:
        rows = []
        for label, digest in sorted(jobs.items()):
            record = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(record["input"] == digest and record["policy"] == FINGERPRINT, "Stale result")
            rows.append(dict(label=label, activated=record["activated"], count=record["count"],
                             scores=record["scores"]))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, rows=rows))
        print("Matched cases", len(rows))


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
