"""Run the local reference fallback as a new candidate, keeping frozen scores immutable."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import confirmation as original
from paired_jobs import (b, base, binding, options, run_jobs, local_client, PLAN_ATTEMPTS,
                         copy_owner_case, ask, wire, validated)
from panel import draws, partition
from routing_check import eligible
from qamc import local_scope

REPAIR = "local-scope-recovery-v1"
COMPARE = "local-scope-comparison-v1"
VERSION = b.fill.sha([original.LOCK, *[
    sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (local_scope.__file__, __file__)]])


class LocalReferences:
    """Preserve every successful parse, including the original owner-case restoration."""
    def __init__(self, client, label):
        self.client = client
        self.label = label
        self.events = []

    def ask(self, address, stage, request):
        value = self.client.ask(address, stage, request)
        if stage not in ("Plan", "Aspects"):
            return value
        last = PLAN_ATTEMPTS - 1 if stage == "Plan" else 2
        if not address.endswith("/" + str(last)):
            return value
        task = json.loads(request["messages"][1]["content"])
        try:
            if stage == "Plan":
                base.plan(task, value)
            else:
                try:
                    binding.slots(task, value)
                except (ValueError, KeyError, TypeError):
                    copy_owner_case(task, value)
            return value
        except (ValueError, KeyError, TypeError):
            amended = local_scope.salvage(task, value, stage)
            self.events.append(dict(stage=stage, retained=len(base.array(amended))))
            return amended


def restored(client, key, task, sources):
    reader = LocalReferences(client, key)
    packet = original.compile_checked(reader, key, task, sources)
    return packet, reader.events


def verify_unchanged(root, out, assets):
    # No model request. Confirm the packet of every complete call to the old candidate.
    local = local_client(out)
    totals = Counter()
    for key, task, sources, _ in original.census(root, assets):
        packet, events = restored(local, key, task, sources)
        assert not events and packet == original.compile_checked(local, key, task, sources)
        totals["advice" if key.startswith("rp/") else "development"] += 1
    cards, _, index, assignments = original.jobs(root)
    for key, (i, k) in index.items():
        prior = json.loads((out / original.OUTPUT / (key + ".json")).read_bytes())
        assert prior["input"] == assignments[key] and (prior["i"], prior["slot"]) == (i, k)
        if prior["outcome"] == "invalid_input":
            totals["unresolved"] += 1
            continue
        c = cards[i]
        packet, events = restored(local, f"{original.OUTPUT}/{key}", c["task"], c["sources"])
        assert not events and b.fill.sha(packet) == prior["packet"]
        totals["confirmed"] += 1
    assert totals == dict(advice=52, development=324, confirmed=490, unresolved=14)
    print("Identical packets and pending draws", dict(totals), flush=True)


def assign(root, name):
    cards, dev, reserve = partition(root)
    if name == REPAIR:
        ledger = json.loads((original.HERE / "reserved.json").read_bytes())
        assert ledger["lock"] == original.LOCK
        assert [r["i"] for r in ledger["rows"]] == reserve
        work = [(r["i"], k) for r in ledger["rows"]
                for k, status in enumerate(r["outcomes"]) if status == "invalid_input"]
        assert len(work) == 14
    else:
        assert name == COMPARE
        ids = sorted(set(cards) - set(dev + reserve))
        assert len(ids) == 199 and set(ids) == set(b.historical())
        work = [(i, k) for i in ids if eligible(cards[i]["task"], cards[i]["sources"])
                for k in draws(cards[i])]
        assert len(work) == 418
    index = {f"{i:03d}-{k}": (i, k) for i, k in work}
    jobs = {label: b.fill.sha([VERSION, name, cards[i]["task"], cards[i]["sources"], k])
            for label, (i, k) in index.items()}
    return cards, jobs, index


def main(args):
    name = COMPARE if args.compare else REPAIR
    root = args.root.resolve()
    if args.verify:
        verify_unchanged(root, args.out, args.assets)
    cards, jobs, index = assign(root, name)
    print(VERSION, name, len(jobs), flush=True)

    def execute(client, label):
        i, k = index[label]
        card = cards[i]
        original_key = f"{original.OUTPUT if name == REPAIR else name}/{label}"
        record = dict(i=i, slot=k, candidate=VERSION)
        try:
            packet, events = restored(client, original_key, card["task"], card["sources"])
        except ValueError as e:
            if not isinstance(e, json.JSONDecodeError) and not str(e).startswith(
                    ("Invalid ", "No unique owner", "Unanchored ", "No intact ",
                     "Missing outer array", "Too many aspects")):
                raise
            return dict(record, outcome="invalid_input", reason=type(e).__name__)
        if name == REPAIR:
            assert events
        answer = ask(client, f"{name}/{label}/writer", "Write-exclusion", wire(base.WRITE, packet, 8192))
        record.update(events=events, packet=b.fill.sha(packet), answer=b.fill.sha(answer),
                      links=sum(len(d["evidence"]) for d in packet["decisions"]))
        req = b.wires.judge_wire(card, answer)
        try:
            score = validated(client, name + "/grade", "PersistJudge", req,
                              lambda x: b.settle.checked_score(card["track"], b.wires.parse_rating(card, x)))
        except ValueError:
            return dict(record, outcome="invalid_grade")
        return dict(record, outcome="graded", rating=score)

    run_jobs(args, name, jobs, execute)


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("--compare", action="store_true")
    p.add_argument("--verify", action="store_true")
    p.add_argument("--assets", type=Path)
    main(p.parse_args())
