"""Fit the task mandate to the previously frozen writer alternatives."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import effect
from paired_jobs import b, validated, options, run_jobs, wire, FINGERPRINT
from confirmation_results import require
from qamc import assignment_scope as policy

NAME = "assignment-scope-v1"
LOCK = b.fill.sha([effect.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                   for f in (__file__, policy.__file__)]])


def prepare(args):
    _, cases = effect.prepare(args)
    groups, queries, keys = {}, {}, {}
    for label, (active, _, arms, _) in sorted(cases.items()):
        original = arms["repeat"][1]
        target = {edge["kind"] for d in original["decisions"] for edge in d["evidence"]
                  if effect.policy.targets(edge, active)}
        require(target == ({"view"} if active else {"constraint"}), "Unexpected target")
        task = original["assignment"]
        digest = b.fill.sha(task)
        key = groups.setdefault(digest, str(len(groups)))
        queries[key] = task
        keys[label] = key
    jobs = {k: b.fill.sha([LOCK, q]) for k, q in queries.items()}
    return jobs, queries, keys


def review(client, task):
    result = {}
    for reader in sorted(policy.READERS, key=lambda r: b.fill.sha([r, task])):
        req = wire(*policy.inquiry(task, reader), 4096)
        result[reader] = validated(client, f"{NAME}/{reader}", "Mandate", req, policy.parse)
    return dict(flags=result)


def main(args):
    jobs, queries, keys = prepare(args)
    print(LOCK, "draws", len(keys), "distinct tasks", len(jobs), flush=True)
    run_jobs(args, NAME, jobs, lambda c, label: review(c, queries[label]))
    if args.replay or args.live:
        flags = {}
        for key, digest in jobs.items():
            data = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(data["input"] == digest and data["policy"] == FINGERPRINT, "Stale result")
            flags[key] = data["flags"]
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, flags=flags, assignment=keys))
        print("choice", {r: dict(Counter(v[r]["choice"] for v in flags.values())) for r in policy.READERS})


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
