"""Exact zero-call ablations of the two gates and individual source deletion.

Replay each arm at the writer input, before consulting any rating. An ablated
packet must equal one of the two real inputs. Never infer scores for new text.
"""
import argparse
from collections import Counter
from pathlib import Path
import json

from paired_jobs import (FINGERPRINT, b, base, local_client, restrict, write)
from panel import draws, partition
from routing_check import eligible

ARMS = ("scoped", "task_gate", "match_gate", "bound")


def gates(task, packets, info):
    # A task-level switch opens on any allowable aspect before reading history.
    # A second switch opens on any successful match, retaining all Scoped links.
    # Only Bound removes individual unassigned links from a nonempty packet.
    scoped, bound = packets["scoped"], packets["bound"]
    empty = dict(assignment=task, decisions=[dict(d, evidence=[]) for d in scoped["decisions"]])
    assert 0 <= info["bound"] <= info["admitted"]
    if not info["aspects"]:
        assert bound == empty
    if not info["bound"]:
        assert bound == empty
    return dict(scoped=scoped, task_gate=scoped if info["aspects"] else empty,
                match_gate=scoped if info["bound"] else empty, bound=bound)


def match_inputs(task, packets, info):
    mapped = {}
    for name, data in gates(task, packets, info).items():
        if data == packets["scoped"]:
            mapped[name] = "scoped"
        elif data == packets["bound"]:
            mapped[name] = "bound"
        else:
            raise ValueError("Ablation would require a new generation")
    return mapped


def compare(items, total):
    groups = {}
    for t in b.persist.TRACKS:
        part = [row for row in items if row["track"] == t]
        counts = {k: sum(r["pass"][k] for r in part) for k in ARMS}
        changes = {}
        for previous, current in zip(ARMS, ARMS[1:]):
            delta = [int(r["pass"][current]) - int(r["pass"][previous]) for r in part]
            diff = [r["changed"][current] for r in part]
            changes[current] = dict(draws=sum(diff), tasks=sum(d > 0 for d in diff),
                                    won=delta.count(1), lost=delta.count(-1))
        groups[t] = dict(n=len(part), passes=counts, effects=changes)
    assert len(items) == total
    return groups


def analyze(root, out):
    cards, dev, _ = partition(root)
    local = local_client(out)
    items = []
    states = Counter()
    for i in dev:
        c = cards[i]
        values = {k: [] for k in ARMS}
        changed = Counter()
        for k in draws(c):
            label = f"{i:03d}-{k}"
            seq = out / "scores" / (label + ".json")
            target = out / "binding" / (label + ".json")
            packets, info = restrict(local, label, c["task"], c["sources"])
            mapped = match_inputs(c["task"], packets, info)
            for pre, nxt in zip(ARMS, ARMS[1:]):
                changed[nxt] += int(mapped[nxt] != mapped[pre])
            states[("empty_before" if not info["admitted"] else
                    "no_aspect" if not info["aspects"] else
                    "no_match" if not info["bound"] else
                    "all_kept" if info["same"] else "part_kept")] += 1
            first, second = (json.loads(f.read_bytes()) for f in (seq, target))
            assert second["policy"] == FINGERPRINT and second["input"] == b.fill.sha(first)
            assert all(second[name] == value for name, value in info.items())
            for arm, expected in (("scoped", first["answers"]["scoped"]), ("bound", second["answer"])):
                assert b.fill.sha(write(local, label, packets, arm)) == expected
            if info["same"]:
                assert first["ratings"]["scoped"] == second["rating"]
            for name, arm in mapped.items():
                score = first["ratings"]["scoped"] if arm == "scoped" else second["rating"]
                values[name].append(b.settle.checked_score(c["track"], score))
        items.append({"i": i, "track": c["track"], "changed": dict(changed),
                      "pass": {name: b.persist.verdict(c["track"], scores)
                               for name, scores in values.items()},
                      "eligible": eligible(c["task"], c["sources"])})
    assert sum(states.values()) == 340
    return dict(states=dict(states), tracks=compare(items, len(dev)), cases=items)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    analysis = analyze(args.root.resolve(), args.out.resolve())
    print(analysis["states"])
    for track, result in analysis["tracks"].items():
        print(track, result)
    if args.save:
        b.fill.save(args.save, dict(states=analysis["states"], tracks=analysis["tracks"]))
