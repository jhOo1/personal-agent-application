"""Projection replay for a task-level, positive-evidence activation candidate."""
import argparse
import json
from pathlib import Path

from paired_jobs import (BIND, VERSION, b, base, binding, encode, local_client, restrict,
                         validated, wire, write)
from panel import draws, partition
from routing_check import eligible
from qamc import preference_activation as candidate


def compile_packet(client, label, task, sources):
    """A fresh run never needs the historical answers, scores or an alternative arm."""
    aspects = validated(client, f"{BIND}/aspects", "Aspects", wire(binding.SLOTS, task, 4096),
                        lambda s: binding.slots(task, s))
    if not aspects:
        plan = validated(client, f"{VERSION}/{label}/Plan", "Plan", wire(base.PLAN, task, 4096),
                         lambda raw: base.plan(task, raw))
        return base.project(task, plan, [], set()), False
    plan, proposals, _, initial = encode(client, label, task, sources)
    links = binding.candidates(plan, proposals, aspects)
    active = False
    if links:
        content = dict(assignment=task, aspects=aspects, links=links)

        def parse(text):
            # Keep the same successful response even if serialization is unusual.
            binding.bind(links, aspects, text)
            return candidate.activation(links, aspects, text)[0]

        active = validated(client, f"{BIND}/{label}/Match", "Match",
                           wire(binding.MATCH, content, 4096), parse)
    return candidate.packet(initial["scoped"], active), active


def select(local, label, task, sources):
    # Derive the candidate from the public task and reader transactions alone.
    assert local.api is None
    result, active = compile_packet(local, label, task, sources)
    packets, info = restrict(local, label, task, sources)
    arm = "scoped" if result == packets["scoped"] else "bound"
    assert result == packets[arm]
    decision = dict(toggled=bool(info["bound"]) != active, active=active,
                    hash=b.fill.sha(result), arm=arm)
    answer = write(local, label, packets, arm)
    return decision, b.fill.sha(answer)


def persist(root, out):
    cards, dev, _ = partition(root)
    local = local_client(out)
    # Freeze the source of every packet before joining to either score file.
    selection = {}
    for i in dev:
        c = cards[i]
        for k in draws(c):
            label = f"{i:03d}-{k}"
            selection[label] = select(local, label, c["task"], c["sources"])
    assert len(selection) == 340
    results = []
    for label, (info, fingerprint) in selection.items():
        if info["arm"] == "scoped":
            r = json.loads((out / "scores" / (label + ".json")).read_bytes())
            assert fingerprint == r["answers"]["scoped"]
            vote = r["ratings"]["scoped"]
        else:
            r = json.loads((out / "binding" / (label + ".json")).read_bytes())
            assert fingerprint == r["answer"]
            vote = r["rating"]
        assert info["hash"] == r["packet_hashes"][info["arm"]]
        results.append(dict(label=label, i=r["i"], k=r["slot"], vote=vote, **info))
    return results


def report_persist(root, out):
    cards, dev, _ = partition(root)
    records = persist(root, out)
    outcomes = json.loads((Path(__file__).parent / "development.json").read_bytes())
    track = {}
    for t in b.persist.TRACKS:
        ids = [i for i in dev if cards[i]["track"] == t]
        passes = {m: {} for m in ("v41", "MEMGATE", "active", "active_routed")}
        for i in ids:
            values = [r["vote"] for r in records if r["i"] == i]
            assert len(values) == len(draws(cards[i]))
            old = next(row for row in outcomes["cases"] if row["i"] == i)
            passes["v41"][i] = int(b.persist.verdict(t, old["ratings"]["QAMC"]))
            passes["MEMGATE"][i] = int(b.persist.verdict(t, old["ratings"]["MEMGATE"]))
            passes["active"][i] = int(b.persist.verdict(t, values))
            flag = eligible(cards[i]["task"], cards[i]["sources"])
            assert old["routed"] == flag
            passes["active_routed"][i] = passes["active" if flag else "v41"][i]
        track[t] = {"n": len(ids), "passes": {m: sum(v.values()) for m, v in passes.items()}}
        for prior in ("v41", "MEMGATE"):
            delta = [passes["active_routed"][i] - passes[prior][i] for i in ids]
            track[t]["routed_vs_" + prior] = [delta.count(1), delta.count(-1)]
    means = {m: round(sum(100 * g["passes"][m] / g["n"] for g in track.values()) / 3, 3)
             for m in passes}
    return dict(tracks=track, means=means, syntax_changes=[r["label"] for r in records if r["toggled"]],
                active_count=sum(r["active"] for r in records),
                use_scoped=[r["label"] for r in records if r["active"]])


def report_advice(out, assets):
    from advice import cases, readout, FIELDS
    local = local_client(out)
    data = cases(assets)
    selection = {key: select(local, "rp/" + key, task, sources)
                 for key, (task, sources, _) in data.items()}
    ledger = readout(out, {k: b.fill.sha(v) for k, v in data.items()})
    for row in ledger:
        decision, fingerprint = selection[row["label"]]
        arm = decision["arm"]
        assert row["answers"][arm] == fingerprint
        assert row["packet_hashes"][arm] == decision["hash"]
        row["metrics"]["active"] = row["metrics"][arm]
    summary = {}
    for name in ("all", "single", "multi", "explicit", "implicit"):
        group = [row for row in ledger if name == "all" or name in row["label"].split("-")]
        values = {}
        for field in FIELDS:
            pairs = [r for r in group if all(r["metrics"][m][field] is not None
                                              for m in ("v41", "active"))]
            num = sum(r["positions"] for r in pairs) if field == "Micro" else len(pairs)
            values[field] = {"n": num, **{m: sum(r["metrics"][m][field] for r in pairs)
                                           for m in ("v41", "active")}}
        summary[name] = values
    return dict(groups=summary, active_count=sum(entry["active"] for entry, _ in selection.values()),
                use_scoped=[key for key, (entry, _) in selection.items() if entry["active"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--advice-assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    res = (report_advice(args.out, args.advice_assets) if args.advice_assets
           else report_persist(args.root.resolve(), args.out.resolve()))
    if args.save:
        b.fill.save(args.save, res)
    print(json.dumps({k: v for k, v in res.items() if k != "use_scoped"}))
