"""Compare per-decision restrictions on simultaneous soft influences."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import advice
import advice_retest as retest
import authority as parent
from paired_jobs import b, FINGERPRINT, local_client, wire, options, run_jobs, ask, validated
from confirmation_results import TRACKS, require
from qamc import soft_scope as policy

NAME = "soft-scope-v1"
LOCK = b.fill.sha([parent.LOCK, retest.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                              for f in (policy.__file__, __file__)]])


def prepare(args):
    local = local_client(args.out)
    jobs, cases, seen, affected = {}, {}, Counter(), Counter()
    for key, task, sources, ref in parent.assignments(args.root.resolve(), args.assets):
        if key.startswith("rp/"):
            label = key.replace("/", "_")
            client, key, track = retest.Fresh(local), key[3:], "advice"
        else:
            client, label, track = local, key.split("/")[-1], ref["track"]
        seen[track] += 1
        _, packet, _ = parent.candidate.compile_policy(client, key, task, sources)
        prompt, view = parent.candidate.action.writer(packet, "use")
        arms = policy.interventions(view)
        if not arms:
            continue
        require(arms["repeat"] == view, "Original input changed")
        affected[track] += 1
        cases[label] = prompt, arms, ref
        jobs[label] = b.fill.sha([LOCK, label, cases[label]])
    require([seen[t] for t in (*TRACKS, "advice")] == [582, 570, 94, 52], "Missing cases")
    require([affected[t] for t in (*TRACKS, "advice")] == [10, 1, 23, 8], "Unexpected scope")
    print(LOCK, dict(affected), flush=True)
    return jobs, cases


def execute(client, label, case, assets):
    prompt, arms, ref = case
    counts, answers, metrics = {}, {}, {}
    for arm in sorted(arms, key=lambda k: b.fill.sha([label, k])):
        view = arms[arm]
        counts[arm] = [len(d["evidence"]) for d in view["decisions"]]
        answers[arm] = ask(client, f"{NAME}/{label}/writer", "Write-exclusion", wire(prompt, view, 8192))
    require(counts["count"] == counts["none"], "Length mismatch")

    class Grader:
        def ask(self, slot, stage, req):
            return client.ask(NAME + "/" + slot, stage, req)

    for arm, ans in answers.items():
        if label.startswith("rp_"):
            scores = advice.grade(ref, ans, assets, Grader())
            require(None not in scores.values(), "Missing field")
            metrics[arm] = scores
        else:
            metrics[arm] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, ans),
                                     lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
    return dict(scores=metrics, counts=counts, matched=arms["count"] == arms["none"],
                answers={k: b.fill.sha(v) for k, v in answers.items()})


def main(args):
    jobs, cases = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, l: execute(c, l, cases[l], args.assets))
    if args.live or args.replay:
        rows = {}
        for label, digest in jobs.items():
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Stale job")
            row.pop("answers")
            rows[label] = row
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, changes=rows))


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
