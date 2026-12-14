"""Recover only confirmed circumstances after a closed task. No new upstream plans."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
import json

import advice
import authority
import target_run
from activation import compile_packet
from local_scope_run import LocalReferences
from paired_jobs import b, encode, FINGERPRINT, local_client, options, run_jobs, validated, wire
from qamc import referent as policy
from soft_recovery import retry_writer
from confirmation_results import TRACKS, require

NAME = "restore-referent-v1"
LOCK = b.fill.sha([target_run.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                      for f in (policy.__file__, __file__)]])


def prepare(args):
    client = local_client(args.out)
    jobs, cases, seen, counts = {}, {}, Counter(), Counter()
    for key, task, sources, ref in authority.assignments(args.root.resolve(), args.assets):
        advice_case = key.startswith("rp/")
        track = "advice" if advice_case else ref["track"]
        seen[track] += 1
        local = LocalReferences(client, key)
        _, active = compile_packet(local, key, task, sources)
        if active:
            continue
        scoped = encode(local, key, task, sources)[3]["scoped"]
        proposals = policy.candidates(scoped, active)
        if not proposals:
            continue
        _, packet, _ = authority.candidate.compile_policy(client, key, task, sources)
        prompt, view = authority.candidate.action.writer(packet, "use")
        if target_run.policy.target(view, active) != "unchanged":
            direct = target_run.scope
            req = wire(*direct.inquiry(task, "direct"), 4096)
            flags = validated(client, target_run.NAME + "/direct", "Mandate", req, direct.parse)
            prompt, view = target_run.policy.compile_input(prompt, view, active, flags)
        policy.project(prompt, view, scoped, active, [])
        label = key.replace("/", "_") if advice_case else key.split("/")[-1]
        cases[label] = prompt, view, scoped, ref
        counts[track] += 1
        jobs[label] = b.fill.sha([LOCK, label, cases[label]])
    require([seen[t] for t in (*TRACKS, "advice")] == [582, 570, 94, 52], "Input drift")
    require([counts[t] for t in (*TRACKS, "advice")] == [273, 72, 5, 2], "Different trigger")
    print(LOCK, len(cases), "eligible", dict(counts), flush=True)
    return jobs, cases


def review(client, task, options):
    reads = {}
    for name in sorted(policy.READERS, key=lambda n: b.fill.sha([task, n])):
        req = wire(*policy.inquiry(task, options, name), 4096)
        try:
            reads[name] = validated(client, NAME + "/" + name, "Referent", req,
                                    partial(policy.parse, task, options))
        except ValueError as exc:
            if str(exc) != "Invalid Referent after 3 attempts":
                raise
            reads[name] = None
    return reads


class Grader:
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, req):
        return self.client.ask(NAME + "/" + slot, stage, req)


def evaluate(client, label, case, assets):
    prompt, view, scoped, ref = case
    options = policy.candidates(scoped, False)
    reads = review(client, view["assignment"], options)
    output = dict(n=len(options), choices=reads, records={})
    if not any(reads.values()):
        return output
    guided = prompt if policy.GUIDANCE in prompt else prompt + "\n" + policy.GUIDANCE
    arms = {"repeat": (prompt, view), "guide": (guided, view)}
    for name, mask in reads.items():
        arms[name] = policy.project(prompt, view, scoped, False, mask or [])
        if mask:
            require(arms[name][0] == guided, "Changed writing prompt")
    answers, groups = {}, {}
    for name in sorted(arms, key=lambda n: b.fill.sha([label, n])):
        req = wire(*arms[name], 8192)
        digest = groups[name] = b.fill.sha(req)
        if digest not in answers:
            answers[digest] = retry_writer(client, NAME + "/" + label, "Write-exclusion", req)
    for h, ans in answers.items():
        if label.startswith("rp_"):
            score = advice.grade(ref, ans, assets, Grader(client))
            require(None not in score.values(), "Missing grade")
        else:
            score = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, ans),
                              lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
        for name in arms:
            if groups[name] == h:
                output["records"][name] = dict(writer=h, answer=b.fill.sha(ans), score=score)
    return output


def main(args):
    jobs, cases = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, l: evaluate(c, l, cases[l], args.assets))
    if args.live or args.replay:
        data = {}
        for label, digest in jobs.items():
            r = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(r["input"] == digest and r["policy"] == FINGERPRINT, "Stale output")
            ids = {}
            for item in r["records"].values():
                h = item["writer"]
                require(ids.setdefault(h, item) == item, "Resampled identical input")
            data[label] = dict(n=r["n"], choices=r["choices"], groups={
                a: list(ids).index(m["writer"]) for a, m in r["records"].items()},
                scores={a: m["score"] for a, m in r["records"].items()})
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, rows=data))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
