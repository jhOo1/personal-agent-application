"""Paired writer-only intervention on every compiled background link in development."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from local_scope_run import (VERSION, restored, original, partition, eligible, draws, run_jobs,
                             wire, ask, validated, local_client, b, options)
from local_scope_results import recovered
from confirmation_results import TRACKS, passed, extension
from qamc import situational_use as action
from advice import grade, FIELDS

HERE = original.HERE
NAME = "situation-use-v1"
FINGERPRINT = b.fill.sha([VERSION, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                    for f in (__file__, action.__file__)]])
ARMS = ("repeat", "omit", "use")


def cohort(root, assets):
    yield from original.census(root, assets)
    cards, _, reserve = partition(root)
    for i in reserve:
        c = cards[i]
        if eligible(c["task"], c["sources"]):
            for k in draws(c):
                yield f"{original.OUTPUT}/{i:03d}-{k}", c["task"], c["sources"], c


def setup(root, out, assets):
    local = local_client(out)
    jobs, packets = {}, {}
    counts = Counter()
    for key, t, sources, ref in cohort(root, assets):
        packet, _ = restored(local, key, t, sources)
        if not action.affected(packet):
            continue
        label = key.removeprefix(original.OUTPUT + "/").replace("/", "_")
        assert label not in packets
        packets[label] = (packet, ref)
        counts["advice" if key.startswith("rp/") else ref["track"]] += 1
    assert counts == dict(zip((*TRACKS, "advice"), (66, 13, 18, 1)))
    for label, (packet, ref) in packets.items():
        for arm in ARMS:
            jobs[f"{arm}-{label}"] = b.fill.sha([FINGERPRINT, arm, label, packet, ref])
    return jobs, packets


def evaluate(client, identifier, packet, ref, assets):
    arm, label = identifier.split("-", 1)
    instruction, view = action.writer(packet, arm)
    answer = ask(client, f"{NAME}/{identifier}/writer", "Write-exclusion", wire(instruction, view, 8192))
    if label.startswith("rp_"):
        score = grade(ref, answer, assets, client)
        if any(score[k] is None for k in FIELDS):
            raise ValueError("Missing advice grade")
    else:
        score = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                          lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
    return dict(label=label, arm=arm, packet=b.fill.sha(view), answer=b.fill.sha(answer), score=score)


def panels():
    dev = json.loads((HERE / "screen.json").read_bytes())
    repair = json.loads((HERE / "local_recovery.json").read_bytes())
    post, _ = recovered(repair["receipts"])
    initial = {r["i"]: r["scores"]["checked"] for r in dev["persist_cases"]}
    initial.update({r["i"]: r["ratings"] for r in post})
    advice = {r["label"]: r["scores"]["checked"] for r in dev["advice_cases"]}
    assert len(initial) == 301 and len(advice) == 52
    return initial, advice


def outcome(changes):
    old = extension()
    initial, advice = panels()
    trial = {m: {i: ratings.copy() for i, ratings in initial.items()} for m in ARMS}
    answers = {m: dict(advice) for m in ARMS}
    for key, scores in changes.items():
        assert set(scores) == set(ARMS)
        for arm, score in scores.items():
            if key.startswith("rp_"):
                assert key[3:] in advice
                answers[arm][key[3:]] = score
            else:
                i, k = map(int, key.split("-"))
                trial[arm][i][k] = score
    trial["before"] = initial
    trial["v41"] = {i: v["draws"]["QAMC"] for i, v in old.items()}
    trial["MemGate"] = {i: v["draws"]["MEMGATE"] for i, v in old.items()}
    answers["before"] = advice
    stats = {}
    for method, records in trial.items():
        stats[method] = {}
        fractions = []
        for t in TRACKS:
            ids = [i for i in old if old[i]["track"] == t]
            ds = [int(passed(t, records[i])) - int(passed(t, trial["repeat"][i])) for i in ids]
            count = sum(passed(t, records[i]) for i in ids)
            stats[method][t] = dict(n=len(ids), hits=count, gains=ds.count(1), losses=ds.count(-1))
            fractions.append(count / len(ids))
        stats[method]["mean"] = round(100 * sum(fractions) / 3, 4)
        if method in answers:
            stats[method]["advice"] = {k: sum(r[k] for r in answers[method].values()) for k in FIELDS}
    use = stats["use"]
    gates = dict(
        per_track=all(use[t]["hits"] >= stats["v41"][t]["hits"] for t in TRACKS),
        preserve_benefit=use[TRACKS[2]]["hits"] >= stats["before"][TRACKS[2]]["hits"],
        at_least_repeat=use["mean"] >= stats["repeat"]["mean"],
        better_than_omit=use["mean"] > stats["omit"]["mean"],
        advice=all(use["advice"][f] >= stats["before"]["advice"][f] for f in ("Micro", "Macro"))
               and all(use["advice"][f] <= stats["before"]["advice"][f] for f in ("UPB", "Judge")))
    return dict(version=FINGERPRINT, totals=stats, gates=gates, advance=all(gates.values()), changes=changes)


def main(args):
    jobs, packets = setup(args.root.resolve(), args.out, args.assets)
    print("Writer policy", FINGERPRINT, flush=True)

    def execute(client, identifier):
        _, label = identifier.split("-", 1)
        return evaluate(client, identifier, *packets[label], args.assets)

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        changes = {}
        for identifier, digest in jobs.items():
            r = json.loads((args.out / NAME / (identifier + ".json")).read_bytes())
            assert r["input"] == digest and identifier == r["arm"] + "-" + r["label"]
            changes.setdefault(r["label"], {})[r["arm"]] = r["score"]
        result = outcome(changes)
        print(result["gates"])
        for method, stats in result["totals"].items():
            print(method, [stats[t]["hits"] for t in TRACKS], stats["mean"], stats.get("advice", {}))
        if args.save:
            b.fill.save(args.save, result)


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
