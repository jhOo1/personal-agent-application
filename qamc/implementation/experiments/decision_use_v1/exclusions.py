"""A small intervention on closed assignments that contain proposed hard constraints."""
import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path

from paired_jobs import (VERSION, b, base, encode, local_client, options, restrict,
                         run_jobs, validated, wire, write, ask)
from activation import compile_packet
from advice import cases, grade
from panel import draws, partition
from routing_check import eligible
from qamc import feasibility_scope as rule

NAME = "constraint-exclusion-v1"
MODULE = b.fill.sha(Path(rule.__file__).read_text(encoding="utf-8"))


def check(client, key, task, scoped, proposals):
    req = wire(rule.CHECK, dict(assignment=task, proposals=proposals), 8192)
    accepted, rejected = validated(client, f"{NAME}/{key}/verify", "Exclusion", req,
                                   partial(rule.exclusions, task, proposals))
    return rule.filter_packet(scoped, accepted), dict(accepted=len(accepted), rejected=rejected)


def census(root, assets):
    cards, dev, _ = partition(root)
    for i in dev:
        t, s = cards[i]["task"], cards[i]["sources"]
        if eligible(t, s):
            for k in draws(cards[i]):
                yield f"{i:03d}-{k}", t, s, cards[i]
    for label, (t, s, ref) in cases(assets).items():
        yield "rp/" + label, t, s, ref


def labelof(key):
    return key.replace("/", "_")


def policy_input(client, key, task, sources):
    packet, active = compile_packet(client, key, task, sources)
    scoped = encode(client, key, task, sources)[3]["scoped"]
    options = [] if active else rule.shortlist(scoped, sources)
    return packet, scoped, options


def screen(args):
    private = local_client(args.out)
    tasks, jobs = {}, {}
    for key, t, s, ref in census(args.root.resolve(), args.assets):
        current, scoped, proposals = policy_input(private, key, t, s)
        if not proposals:
            continue
        assert not any(d["evidence"] for d in current["decisions"])
        label = labelof(key)
        tasks[label] = key, t, s, ref, scoped, proposals
        jobs[label] = b.fill.sha([MODULE, t, s, scoped, proposals])
    assert len(jobs) == 40 and sum(k.startswith("rp_") for k in jobs) == 20

    def execute(client, label):
        key, t, s, ref, scoped, proposals = tasks[label]
        packet, meta = check(client, key, t, scoped, proposals)
        packets, _ = restrict(private, key, t, s)
        reuse = next((arm for arm in ("scoped", "bound") if packets[arm] == packet), None)
        if reuse:
            answer = write(private, key, packets, reuse)
        else:
            answer = ask(client, f"{NAME}/{key}/writer", "Write-exclusion", wire(base.WRITE, packet, 8192))
        if key.startswith("rp/"):
            metrics = grade(ref, answer, args.assets, client)
        else:
            req = b.wires.judge_wire(ref, answer)
            metrics = validated(client, f"{VERSION}/grade", "PersistJudge", req,
                                lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
        return dict(key=key, reuse=reuse, answer=b.fill.sha(answer), packet=b.fill.sha(packet),
                    metrics=metrics, proposed=len(proposals), **meta)

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        rows = [json.loads((args.out / NAME / (k + ".json")).read_bytes()) for k in jobs]
        print("same-packet sources", Counter(r["reuse"] for r in rows))
        print("with a validated exclusion", sum(bool(r["accepted"]) for r in rows))
        for row in rows:
            if row["key"].startswith("rp/"):
                assert None not in row["metrics"].values()


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    screen(parser.parse_args())
