"""A matched link-count comparison. Inputs only decide eligibility and the draw."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from random import Random

from paired_jobs import (VERSION, ask, b, base, local_client, options, restrict,
                         run_jobs, validated, wire)
from panel import draws, partition

SEED = "equal-count-20261215-1"
NAME = "equal-count"


def flatten(packet):
    return [(d["index"], e) for d in packet["decisions"] for e in d["evidence"]]


def signature(entries):
    # Hold fixed the numbers of links, kinds and distinct sources, and the
    # exact binding requirements. Roles, decisions and quoted spans can vary.
    return (Counter(e["kind"] for _, e in entries), len({e["source"] for _, e in entries}),
            [(d, e) for d, e in entries if e["kind"] == "constraint"])


def choose(packets):
    scoped, bound = packets["scoped"], packets["bound"]
    pool, target = flatten(scoped), flatten(bound)
    if not 0 < len(target) < len(pool):
        return bound, 1
    key = signature(target)
    assert len(pool) <= 20  # Exact enumeration on this fixed development panel.
    rng = Random(b.fill.sha([SEED, scoped]))
    chosen, possible, seen = None, 0, False
    for subset in combinations(range(len(pool)), len(target)):
        candidate = [pool[k] for k in subset]
        if signature(candidate) != key:
            continue
        seen |= candidate == target
        possible += 1
        # Reservoir sample each complete feasible set uniformly, including Bound.
        if rng.randrange(possible) == 0:
            chosen = candidate
    assert seen and chosen is not None
    picked = [dict(d, evidence=[e for j, e in chosen if j == d["index"]])
              for d in scoped["decisions"]]
    result = dict(scoped, decisions=picked)
    assert signature(flatten(result)) == key
    return result, possible


def main(args):
    cards, dev, _ = partition(args.root.resolve())
    local = local_client(args.out)
    table, jobs, selected = {}, {}, {}
    for i in dev:
        c = cards[i]
        for k in draws(c):
            label = f"{i:03d}-{k}"
            link_row = args.out / "binding" / (label + ".json")
            if not link_row.is_file() and not (args.live or args.replay):
                continue
            packets, info = restrict(local, label, c["task"], c["sources"])
            packet, n = choose(packets)
            same = packet == packets["bound"]
            row = json.loads(link_row.read_bytes())
            assert all(row[field] == value for field, value in info.items())
            table[label] = dict(i=i, slot=k, possible=n, same=same, draw=b.fill.sha(packet),
                                bound=row["rating"], answer=row["answer"])
            if not same:
                selected[label] = packet
                jobs[label] = b.fill.sha([SEED, info, packet])
    changed = {v["i"] for v in table.values() if not v["same"]}
    possible = {v["i"] for v in table.values() if v["possible"] > 1}
    print("draws", len(table), "tasks with alternatives", len(possible),
          "tasks with changed samples", len(changed), "new generations", len(jobs))
    if not (args.live or args.replay):
        return
    assert len(table) == 340

    def execute(client, label):
        record = table[label]
        c = cards[record["i"]]
        req = wire(base.WRITE, selected[label], 8192)
        answer = ask(client, f"{SEED}/{label}/Write/0", "Write-count", req)
        if b.fill.sha(answer) == record["answer"]:
            rating = record["bound"]
        else:
            grading = b.wires.judge_wire(c, answer)
            rating = validated(client, f"{VERSION}/grade", "PersistJudge", grading,
                               lambda raw: b.settle.checked_score(c["track"], b.wires.parse_rating(c, raw)))
        return dict(answer=b.fill.sha(answer), rating=rating, i=record["i"], slot=record["slot"])

    if jobs:
        run_jobs(args, NAME, jobs, execute)
    for key, row in table.items():
        if row["same"]:
            row["blind"] = row["bound"]
        else:
            item = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            assert item["input"] == jobs[key]
            row["blind"] = item["rating"]
    counts = {}
    for t in b.persist.TRACKS:
        ids = {i for i in dev if cards[i]["track"] == t}
        stats = dict(n=len(ids), alternatives=len(possible & ids), changed=len(changed & ids))
        vals = {}
        for i in sorted(ids):
            rows = [table[f"{i:03d}-{k}"] for k in draws(cards[i])]
            vals[i] = {arm: int(b.persist.verdict(t, [r[arm] for r in rows]))
                       for arm in ("blind", "bound")}
        deltas = [row["bound"] - row["blind"] for row in vals.values()]
        counts[t] = dict(**stats, blind=sum(r["blind"] for r in vals.values()),
                         bound=sum(r["bound"] for r in vals.values()), gains=deltas.count(1),
                         losses=deltas.count(-1))
        print(t, counts[t])
    if args.save:
        b.fill.save(args.save, dict(seed=SEED, tracks=counts, draws=len(jobs),
                                    changed={k: table[k]["blind"] for k in sorted(jobs)}))


if __name__ == "__main__":
    from pathlib import Path
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
