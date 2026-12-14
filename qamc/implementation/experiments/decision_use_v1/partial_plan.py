"""What may a recovered partial list of personal aspects authorize?"""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
import json

import authority as parent
import advice_retest as retest
import advice
from activation import compile_packet
from local_scope_run import LocalReferences
from paired_jobs import (BIND, b, binding, validated, options, wire, run_jobs, local_client, encode, ask,
                         FINGERPRINT)
from qamc import feasibility_scope as verify, preference_activation as activation
from confirmation_results import TRACKS, require

NAME = "partial-plan-v1"
LOCK = b.fill.sha([parent.LOCK, retest.LOCK, sha256(Path(__file__).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest()])
ARMS = ("repeat", "linked", "verified", "empty")


def decisions(client, key, task, records):
    local = LocalReferences(client, key)
    aspects = validated(local, f"{BIND}/aspects", "Aspects", wire(binding.SLOTS, task, 4096),
                        partial(binding.slots, task))
    _, active = compile_packet(LocalReferences(client, key), key, task, records)
    _, packet, _ = parent.candidate.compile_policy(client, key, task, records)
    prompt, view = parent.candidate.action.writer(packet, "use")
    edges = [e for d in view["decisions"] for e in d["evidence"]]
    audit = dict(count=len(aspects), salvaged=bool(local.events), active=active, edges=len(edges),
                 sources=len({e["source"] for e in edges}))
    return audit, aspects, prompt, view


def matches(client, key, task, records, aspects):
    plan, proposals, visible, packets = encode(LocalReferences(client, key), key, task, records)
    links = binding.candidates(plan, proposals, aspects)
    body = dict(assignment=task, aspects=aspects, links=links)
    pairs = validated(client, f"{BIND}/{key}/Match", "Match", wire(binding.MATCH, body, 4096),
                      lambda raw: binding.bind(links, aspects, activation.normalize_pairs(raw))[0])
    require(pairs, "Expected a valid match")
    linked = binding.project(task, plan, proposals, visible, pairs)
    return packets["scoped"], parent.candidate.action.writer(linked, "use")[1]


def prepare(args):
    local = local_client(args.out)
    fresh = retest.Fresh(local)
    retest_rows = {r["label"]: r for r in json.loads(
        (parent.candidate.HERE / "advice_retest.json").read_bytes())["rows"]}
    jobs, cases, info = {}, {}, {}
    counts = Counter()
    for key, task, records, ref in parent.assignments(args.root.resolve(), args.assets):
        previous = None
        if key.startswith("rp/"):
            label = key.replace("/", "_")
            previous = decisions(local, key, task, records)[0]
            client, key = fresh, key[3:]
            track = "advice"
        else:
            label = key.split("/")[-1]
            client, track = local, ref["track"]
        stats, aspects, prompt, view = decisions(client, key, task, records)
        if previous is not None:
            require(stats["edges"] == retest_rows[key]["edges"], "Not the same retest input")
            info[label] = dict(previous=previous, current=stats)
        elif stats["salvaged"]:
            info[label] = dict(current=stats)
        if not stats["salvaged"] or not stats["active"]:
            continue
        scoped, linked = matches(client, key, task, records, aspects)
        cases[label] = task, records, prompt, view, linked, scoped, ref
        jobs[label] = b.fill.sha([LOCK, label, cases[label]])
        counts[track] += 1
    require(counts == {TRACKS[0]: 1, TRACKS[2]: 3, "advice": 8}, "Changed partial-plan scope")
    print(LOCK, dict(counts), flush=True)
    return jobs, cases, info


def execute(client, label, case, assets):
    task, records, prompt, view, linked, scoped, ref = case
    proposals = verify.shortlist(scoped, records)
    accepted = set()
    if proposals:
        req = wire(verify.CHECK, dict(assignment=task, proposals=proposals), 8192)
        accepted, _ = validated(client, f"{NAME}/{label}/check", "Exclusion", req,
                                partial(verify.exclusions, task, proposals))
    variants = dict(repeat=view, linked=linked, verified=verify.filter_packet(scoped, accepted),
                    empty=verify.filter_packet(scoped, set()))
    answers, scores, counts = {}, {}, {}
    for arm in sorted(ARMS, key=lambda a: b.fill.sha([label, a])):
        data = variants[arm]
        require(data["assignment"] == task and len(data["decisions"]) == len(view["decisions"]),
                "Changed decision list")
        for a, d in zip(view["decisions"], data["decisions"], strict=True):
            require(dict(d, evidence=[]) == dict(a, evidence=[]), "Changed anchor")
        counts[arm] = sum(len(d["evidence"]) for d in data["decisions"])
        answers[arm] = ask(client, f"{NAME}/{label}/writer", "Write-exclusion", wire(prompt, data, 8192))

    class Grader:
        def ask(self, slot, stage, request):
            return client.ask(NAME + "/" + slot, stage, request)

    for arm, ans in answers.items():
        if label.startswith("rp_"):
            scores[arm] = advice.grade(ref, ans, assets, Grader())
            require(None not in scores[arm].values(), "Missing grade")
        else:
            scores[arm] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, ans),
                                    lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
    return dict(scores=scores, counts=counts, answers={k: b.fill.sha(v) for k, v in answers.items()})


def main(args):
    jobs, cases, info = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: execute(c, k, cases[k], args.assets))
    if args.replay or args.live:
        changes = {}
        for label, digest in jobs.items():
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row["input"] == digest and row["policy"] == FINGERPRINT, "Stale result")
            changes[label] = dict(scores=row["scores"], counts=row["counts"])
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, status=info, changes=changes))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
