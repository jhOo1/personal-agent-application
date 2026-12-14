"""Evaluate beneficiary binding on the original 120 development tasks only."""
import argparse
import json

from paired_jobs import (POLICY, VERSION, b, encode, local_client, options,
                         restrict, run_jobs, validated, write)
from panel import draws, partition

NAME = "binding"


def main(args):
    cards, dev, _ = partition(args.root.resolve())
    local = local_client(args.out)
    jobs = {}
    index = {}
    for i in dev:
        c = cards[i]
        for k in draws(c):
            label = f"{i:03d}-{k}"
            file = args.out / "scores" / (label + ".json")
            if not file.exists() and not (args.live or args.replay):
                continue
            old = json.loads(file.read_bytes())
            assert old["policy"] == POLICY and old["i"] == i and old["slot"] == k
            assert old["input_sha256"] == b.fill.sha([c["task"], c["sources"]])
            index[label] = (i, k, old)
            jobs[label] = b.fill.sha(old)
    if args.live or args.replay:
        assert len(jobs) == 340
    else:
        # Check original plan, source and answer caching without charging a call.
        for label, (i, k, old) in index.items():
            c = cards[i]
            packets = encode(local, label, c["task"], c["sources"])[-1]
            assert old["packet_hashes"]["scoped"] == b.fill.sha(packets["scoped"])
            assert old["answers"]["scoped"] == b.fill.sha(write(local, label, packets, "scoped"))

    def execute(client, label):
        i, k, old = index[label]
        c = cards[i]
        packets, info = restrict(client, label, c["task"], c["sources"], replay_base=local)
        assert old["packet_hashes"]["scoped"] == info["packet_hashes"]["scoped"]
        assert old["retained"] == info["admitted"]
        answer = write(local if info["same"] else client, label, packets, "bound")
        answer_hash = b.fill.sha(answer)
        if info["same"]:
            assert answer_hash == old["answers"]["scoped"]
        if answer_hash == old["answers"]["scoped"]:
            rating = old["ratings"]["scoped"]
        else:
            req = b.wires.judge_wire(c, answer)
            rating = validated(client, f"{VERSION}/grade", "PersistJudge", req,
                               lambda raw: b.settle.checked_score(c["track"], b.wires.parse_rating(c, raw)))
        return dict(i=i, slot=k, answer=answer_hash, rating=rating, **info)

    run_jobs(args, NAME, jobs, execute)


if __name__ == "__main__":
    main(options(argparse.ArgumentParser(description=__doc__)).parse_args())
