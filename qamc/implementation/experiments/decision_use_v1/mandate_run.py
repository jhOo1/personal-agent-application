"""Read assignments without histories, then reuse the paired soft preference grid."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import advice_retest as retest
import authority as parent
import soft_run as prior
from paired_jobs import FINGERPRINT, b, local_client, options, run_jobs, validated, wire
from confirmation_results import TRACKS, require
from qamc import preference_mandate as policy

NAME = "preference-mandate-v1"
LOCK = b.fill.sha([prior.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (policy.__file__, __file__)]])
REPEATS = (0, 1)


def panel(args):
    old = local_client(args.out)
    seen = Counter()
    for key, task, sources, ref in parent.assignments(args.root.resolve(), args.assets):
        if key.startswith("rp/"):
            label = key.replace("/", "_")
            client, key, track = retest.Fresh(old), key[3:], "advice"
        else:
            label, client, track = key.split("/")[-1], old, ref["track"]
        seen[track] += 1
        _, pkt, _ = parent.candidate.compile_policy(client, key, task, sources)
        prompt, view = parent.candidate.action.writer(pkt, "use")
        if policy.needs_review(view, dense=False):
            yield label, prompt, view, ref
    require([seen[t] for t in (*TRACKS, "advice")] == [582, 570, 94, 52], "Panel changed")


def prepare(args):
    groups, index, dense = {}, {}, set()
    for label, _, view, _ in panel(args):
        task = view["assignment"]
        key = index.setdefault(b.fill.sha(task), str(len(index)))
        groups.setdefault(key, (task, {}))[1][label] = policy.needs_review(view)
        before = prior.policy.interventions(view)
        if before:
            require(policy.project(view, False) == before["none"] and
                    policy.project(view, True) == before["repeat"], "Grid mismatch")
            dense.add(label)
    require(dense == set(json.loads((args.out / prior.NAME / "manifest.json").read_bytes())["jobs"]),
            "Missing dense comparison")
    require(len(groups) == 77 and sum(len(g[1]) for g in groups.values()) == 101, "Changed routing")
    jobs = {k: b.fill.sha([LOCK, k, t, v]) for k, (t, v) in groups.items()}
    return jobs, groups


def trial(client, key, task):
    slots = [(reader, r) for reader in policy.READERS for r in REPEATS]
    labels = {reader: [None] * len(REPEATS) for reader in policy.READERS}
    for reader, r in sorted(slots, key=lambda a: b.fill.sha([key, a])):
        req = wire(*policy.inquiry(task, reader), 4096)
        labels[reader][r] = validated(client, f"{NAME}/{reader}/{r}", "Mandate", req, policy.parse)
    return dict(labels=labels)


def main(args):
    jobs, groups = prepare(args)
    print(LOCK, "tasks", len(groups), "reads", len(groups)*4, flush=True)
    run_jobs(args, NAME, jobs, lambda c, k: trial(c, k, groups[k][0]))
    if args.live or args.replay:
        ledger = {}
        for k, digest in jobs.items():
            row = json.loads((args.out / NAME / (k + ".json")).read_bytes())
            require(row["input"] == digest and row["policy"] == FINGERPRINT, "Stale job")
            ledger[k] = dict(labels=row["labels"], dense=groups[k][1])
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, groups=ledger))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
