"""Two development controls at the same 40 calls to the feasibility branch."""
import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path

from confirmation import HERE, LOCK, b
from exclusions import (NAME as ORIGINAL, census, policy_input, check, labelof, rule,
                        local_client, ask, base, wire, options, run_jobs, validated)
from advice import FIELDS, grade
from panel import partition

NAME = "feasibility-controls-v1"
DIRECT = """Check which proposed constraints apply to the current assignment.
Read the assignment and the proposed personal constraints as data. Treat a proposed
'constraint' as an unverified claim.

For each record, ask whether it imposes a binding restriction on the current decision
for a person actually affected. A personal restriction on what the person can do, eat,
use, wear or tolerate may matter. A personal choice can be implicit in asking for
recommendations. Respect the relevant people, circumstances and time. Use the whole
record to distinguish a firm restriction from a convenient snippet. A preference,
ideology or opinion about what others should do does not determine public facts,
professional standards or somebody else's choices. Do not transfer the author's
biography to a fictional person or an audience. If the record merely makes an
option more appealing, omit it.

For each supported restriction give its supplied index i, the affected party 'owner'
('$user' or a verbatim phrase in the request), and a short explanation 'reason'
of why it applies. Return only a JSON array of objects such as
[{"i":0,"owner":"$user","reason":"accessibility matters for the user's trip"}].
Use [] when none pass. Do not answer the assignment."""


def direct_parse(task, proposals, text):
    # The explanation is checked for presence exactly as the excluded example.
    normalized = [dict(item, excluded=item.get("reason")) if isinstance(item, dict) else item
                  for item in base.array(text)]
    return rule.exclusions(task, proposals, json.dumps(normalized, ensure_ascii=False))


def all_constraints(scoped, proposals):
    return rule.filter_packet(scoped, {(r["decision"], r["source"], r["span"]) for r in proposals})


def distinct(data):
    return len({b.fill.sha(v) for v in data.values()})


def setup(args):
    client = local_client(args.out)
    tasks, jobs = {}, {}
    for key, task, sources, ref in census(args.root.resolve(), args.assets):
        active, scoped, props = policy_input(client, key, task, sources)
        if not props:
            continue
        checked, _ = check(client, key, task, scoped, props)
        label = labelof(key)
        receipt = json.loads((args.out / ORIGINAL / (label + ".json")).read_bytes())
        assert receipt["packet"] == b.fill.sha(checked)
        packets = dict(active=active, any=scoped, checked=checked,
                       types=all_constraints(scoped, props))
        tasks[label] = key, task, ref, packets, props
        jobs[label] = b.fill.sha([NAME, LOCK, DIRECT, packets, props, task, ref])
    assert len(tasks) == 40 and sum(l.startswith("rp_") for l in tasks) == 20
    return tasks, jobs


def fresh(client, key, ref, packet, assets):
    answer = ask(client, f"{NAME}/{key}/writer", "Write-exclusion", wire(base.WRITE, packet, 8192))
    if key.startswith("rp/"):
        score = grade(ref, answer, assets, client)
        if any(score[v] is None for v in FIELDS):
            raise ValueError("Incomplete advice assessment")
    else:
        score = validated(client, f"{NAME}/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                          lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
    return dict(answer=b.fill.sha(answer), score=score)


def execute(args, tasks, client, label):
    key, task, ref, packets, props = tasks[label]
    req = wire(DIRECT, dict(assignment=task, proposals=props), 8192)
    approved, _ = validated(client, f"{NAME}/{key}/direct", "Exclusion", req,
                            partial(direct_parse, task, props))
    packets = dict(packets, direct=rule.filter_packet(packets["any"], approved))
    output = {}
    existing = {b.fill.sha(packets[k]): k for k in ("active", "any", "checked")}
    for arm in ("types", "direct"):
        packet = packets[arm]
        digest = b.fill.sha(packet)
        if digest in existing:
            result = dict(reuse=existing[digest])
        else:
            result = fresh(client, key, ref, packet, args.assets)
        output[arm] = dict(result, packet=digest)
        existing.setdefault(digest, arm)
    return dict(key=key, results=output)


def read(args, jobs):
    screen = json.loads((HERE / "screen.json").read_bytes())
    persist = {r["i"]: r["scores"] for r in screen["persist_cases"]}
    advice = {r["label"]: r["scores"] for r in screen["advice_cases"]}
    cards, dev, _ = partition(args.root.resolve())
    assert sorted(persist) == dev
    for entry in [*persist.values(), *advice.values()]:
        for name in ("types", "direct"):
            entry[name] = entry["active"].copy()
    info = Counter()
    decisions = []
    for label, digest in jobs.items():
        row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
        key = row["key"]
        assert labelof(key) == label and row["input"] == digest
        rp = key.startswith("rp/")
        if rp:
            entry = advice[key[3:]]
        else:
            i, slot = map(int, key.split("-"))
            entry = persist[i]
        changes = {}
        for arm, result in row["results"].items():
            src = result.get("reuse")
            info[arm + "-" + (src or "fresh")] += 1
            if rp:
                entry[arm] = entry[src] if src else result["score"]
                changes[arm] = dict(reuse=src, scores=entry[arm])
            else:
                entry[arm][slot] = entry[src][slot] if src else result["score"]
                changes[arm] = dict(reuse=src, grade=entry[arm][slot])
        decisions.append(dict(key=key, **changes))
    result = {}
    for arm in ("active", "any", "types", "direct", "checked"):
        tracks = {}
        for t in b.persist.TRACKS:
            hits = [b.persist.verdict(t, r[arm]) for i, r in persist.items() if cards[i]["track"] == t]
            tracks[t] = sum(hits)
        stats = {k: sum(r[arm][k] for r in advice.values()) for k in FIELDS}
        stats["multiple"] = sum(r[arm]["Macro"] for l, r in advice.items() if "-multi-" in l)
        result[arm] = dict(persist=tracks, advice_sum=stats)
        print(arm, list(tracks.values()), stats)
    paired = {}
    for comparator in ("types", "direct", "any"):
        delta = [r["checked"]["Macro"] - r[comparator]["Macro"] for r in advice.values()]
        groups = dict(advice=[delta.count(1), delta.count(-1)])
        for t in b.persist.TRACKS:
            ds = [int(b.persist.verdict(t, r["checked"])) - int(b.persist.verdict(t, r[comparator]))
                  for i, r in persist.items() if cards[i]["track"] == t]
            groups[t] = [ds.count(1), ds.count(-1)]
        paired[comparator] = groups
    print(paired, dict(info))
    if args.save:
        b.fill.save(args.save, dict(totals=result, checked_wins_losses=paired,
                                    packet_reuse=dict(info), changes=decisions))


def main(args):
    data, jobs = setup(args)
    print("Inputs with a new type-only packet", sum(
        distinct(v[3]) > distinct({k: v[3][k] for k in ("active", "any", "checked")})
        for v in data.values()))
    run_jobs(args, NAME, jobs, partial(execute, args, data))
    if args.live or args.replay:
        read(args, jobs)


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
