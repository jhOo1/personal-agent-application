"""Repeat decisions and writer calls for role-aware use of personal views."""
import argparse
from hashlib import sha256
from pathlib import Path
import json

import scope_replay as prior
import effect
from confirmation_results import require
from paired_jobs import b, options, run_jobs, validated, wire, ask, FINGERPRINT
from qamc import decision_target as policy
from qamc import assignment_scope as scope

NAME = "decision-target-v1"
LOCK = b.fill.sha([prior.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (policy.__file__, __file__)]])
ARMS = ("repeat", "previous", "direct", "target")


def prepare(args):
    _, cases = effect.prepare(args)
    index, jobs, grouped = {}, {}, {}
    for label, (active, count, arms, ref) in sorted(cases.items()):
        prompt, view = arms["repeat"]
        role = policy.target(view, active)
        require(role != "unchanged", "Missing target")
        task = view["assignment"]
        k = index.setdefault(b.fill.sha(task), str(len(index)))
        grouped.setdefault(k, {})[label] = (active, role, arms, ref)
    require(len(grouped) == 49, "Changed task count")
    for key, group in grouped.items():
        jobs[key] = b.fill.sha([LOCK, key, group])
    return jobs, grouped


class FreshGrading:
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, req):
        return self.client.ask(NAME + "/" + slot, stage, req)


def trial(client, key, group, assets):
    task = next(iter(group.values()))[2]["repeat"][1]["assignment"]
    # New namespace for every call, including both mandate readers.
    flags = {}
    for reader in sorted(scope.READERS, key=lambda a: b.fill.sha([NAME, a, task])):
        req = wire(*scope.inquiry(task, reader), 4096)
        flags[reader] = validated(client, f"{NAME}/{reader}", "Mandate", req, scope.parse)
    rows = {}
    for label, (active, role, arms, ref) in group.items():
        routes = dict(repeat="repeat", previous=scope.route(flags["swap"], active),
                      direct=policy.route(flags["direct"], role), target=policy.route(flags["swap"], role))
        require(policy.compile_input(*arms["repeat"], active, flags["swap"]) == arms[routes["target"]],
                "Compiler and experiment disagree")
        answers = {}
        for a in sorted(set(routes.values()), key=lambda a: b.fill.sha([a, label])):
            req = wire(*arms[a], 8192)
            answers[a] = ask(client, f"{NAME}/{label}/writer", "Write-exclusion", req)
        scores = {}
        for a, answer in answers.items():
            if label.startswith("rp_"):
                scores[a] = effect.grade(ref, answer, assets, FreshGrading(client))
                require(None not in scores[a].values(), "Missing grade")
            else:
                scores[a] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                                      lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
        rows[label] = dict(role=role, scores=scores, answers={a: b.fill.sha(s) for a, s in answers.items()})
    return dict(flags=flags, rows=rows)


def main(args):
    jobs, groups = prepare(args)
    print(LOCK, len(jobs), "assignments", flush=True)
    run_jobs(args, NAME, jobs, lambda c, k: trial(c, k, groups[k], args.assets))
    if args.live or args.replay:
        ledger = {}
        for key, digest in jobs.items():
            data = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(data["input"] == digest and data["policy"] == FINGERPRINT, "Stale trial")
            require(set(data["rows"]) == set(groups[key]), "Incomplete group")
            for row in data["rows"].values():
                row.pop("answers")
            ledger[key] = dict(flags=data["flags"], rows=data["rows"])
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, groups=ledger))


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
