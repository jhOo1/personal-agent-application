"""Test a missing-record reader on positively activated constrained decisions."""
import argparse
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path

from background import (HERE, FINGERPRINT as PRIOR, cohort, panels, action, restored, eligible,
                        b, run_jobs, options, ask, validated, local_client, wire)
from activation import compile_packet
from local_scope_run import LocalReferences
from confirmation_results import TRACKS, extension, passed
from qamc import complementary_records as add

NAME = "complement-v1"
LOCK = b.fill.sha([PRIOR, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                           for f in (__file__, add.__file__)]])
BASE = HERE / "background.json"


def plan(client, key, task, sources):
    packet, events = restored(client, key, task, sources)
    pool = add.candidates(packet, sources, True)
    if pool:
        # Reuses the exact decision and activation receipts.
        _, activated = compile_packet(LocalReferences(client, key), key, task, sources)
        if not activated:
            pool = []
    return packet, pool, events


def expand(client, key, packet, pool):
    if not pool:
        return packet
    request = wire(add.PROMPT, dict(plan=packet, remaining=pool), 8192)
    try:
        return validated(client, NAME + "/" + key + "/read", "Complement", request,
                         partial(add.complete, packet, pool))
    except ValueError as error:
        if not str(error).startswith("Invalid Complement"):
            raise
        return packet


def generate(client, key, packet, card):
    instruction, view = action.writer(packet, "use")
    answer = ask(client, f"{key}/writer", "Write-exclusion", wire(instruction, view, 8192))
    req = b.wires.judge_wire(card, answer)
    rating = validated(client, NAME + "/grade", "PersistJudge", req, lambda x:
                       b.settle.checked_score(card["track"], b.wires.parse_rating(card, x)))
    return dict(packet=b.fill.sha(view), answer=b.fill.sha(answer), score=rating)


def previous():
    before, _ = panels()
    writer = json.loads(BASE.read_bytes())
    assert writer["version"] == PRIOR
    for label, ratings in writer["changes"].items():
        if not label.startswith("rp_"):
            i, k = map(int, label.split("-"))
            before[i][k] = ratings["use"]
    return before


def materialize(rows):
    base = previous()
    repeat, plus = ({i: list(x) for i, x in base.items()} for _ in range(2))
    for row in rows:
        if row["added"]:
            for name, table in [("repeat", repeat), ("plus", plus)]:
                table[row["i"]][row["slot"]] = row[name]
    return base, repeat, plus


def report(rows):
    prev = extension()
    before, repeat, plus = materialize(rows)
    whole = {}
    for method, scores in (("use", before), ("repeated", repeat), ("expanded", plus)):
        data = {}
        for t in TRACKS:
            ids = [i for i in prev if prev[i]["track"] == t]
            hit = [int(passed(t, scores[i])) for i in ids]
            delta = [x - passed(t, repeat[i]) for i, x in zip(ids, hit, strict=True)]
            data[t] = dict(hits=sum(hit), n=len(ids), gains=delta.count(1), losses=delta.count(-1))
        data["mean"] = round(100 * sum(data[t]["hits"] / data[t]["n"] for t in TRACKS) / 3, 4)
        whole[method] = data
    p = whole["expanded"]
    advance = (all(p[t]["hits"] >= v for t, v in zip(TRACKS, (126, 106, 21), strict=True))
               and p["mean"] > whole["use"]["mean"] and p["mean"] > whole["repeated"]["mean"])
    return dict(version=LOCK, changed=sum(bool(r["added"]) for r in rows), totals=whole,
                advance=advance, trials=rows)


def main(args):
    local = local_client(args.out)
    jobs, tasks, sizes = {}, {}, Counter()
    for key, task, sources, ref in cohort(args.root.resolve(), args.assets):
        packet, pool, _ = plan(local, key, task, sources)
        if pool:
            label = key.rsplit("/", 1)[-1]
            assert not key.startswith("rp/") and label not in tasks
            sizes[ref["track"]] += 1
            tasks[label] = packet, pool, ref
            jobs[label] = b.fill.sha([LOCK, label, packet, pool, ref])
    print(LOCK, dict(sizes), flush=True)
    assert sizes == dict(zip(TRACKS, (8, 3, 17), strict=True))

    def execute(client, label):
        packet, pool, ref = tasks[label]
        updated = expand(client, label, packet, pool)
        old = sum(len(d["evidence"]) for d in packet["decisions"])
        new = sum(len(d["evidence"]) for d in updated["decisions"])
        i, k = map(int, label.split("-"))
        row = dict(i=i, slot=k, added=new - old)
        if updated != packet:
            for method, data in (("repeat", packet), ("plus", updated)):
                row[method] = generate(client, f"{NAME}/{label}/{method}", data, ref)
        return row

    run_jobs(args, NAME, jobs, execute)
    if args.replay or args.live:
        rows = []
        for label in sorted(jobs):
            r = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            assert r["input"] == jobs[label] and label == f"{r['i']:03d}-{r['slot']}"
            item = {field: r[field] for field in ("i", "slot", "added")}
            if r["added"]:
                item.update(repeat=r["repeat"]["score"], plus=r["plus"]["score"])
            rows.append(item)
        result = report(rows)
        print({k: v for k, v in result.items() if k != "trials"})
        if args.save:
            b.fill.save(args.save, result)


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
