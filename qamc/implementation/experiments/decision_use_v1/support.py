"""Writer intervention reusing the first read. No second reader."""
import argparse
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json

from background import (HERE, FINGERPRINT as PRIOR, cohort, action, restored, panels,
                        b, run_jobs, options, ask, validated, local_client, wire)
from activation import compile_packet
from local_scope_run import LocalReferences
from confirmation_results import TRACKS, extension, passed
from paired_jobs import encode
from advice import FIELDS, grade
from qamc import optional_support as support

NAME = "optional-support-v1"
LOCK = b.fill.sha([PRIOR, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                           for f in (__file__, support.__file__)]])


def compile_policy(client, key, task, sources):
    old, events = restored(client, key, task, sources)
    local = LocalReferences(client, key)
    if not any(d["kind"] == "fit" for d in old["decisions"]):
        return old, old, events
    # All reader queries below reuse identical requests from the first pass.
    _, active = compile_packet(local, key, task, sources)
    if not active:
        return old, old, events
    _, proposals, _, _ = encode(local, key, task, sources)
    return old, support.project(old, sources, proposals, active), events


def prior():
    persistence, advice = panels()
    journal = json.loads((HERE / "background.json").read_bytes())
    assert journal["version"] == PRIOR
    for k, scores in journal["changes"].items():
        if k.startswith("rp_"):
            advice[k[3:]] = scores["use"]
        else:
            i, j = map(int, k.split("-"))
            persistence[i][j] = scores["use"]
    return persistence, advice


def apply_rows(rows, arm):
    persistence, advice = prior()
    for row in rows:
        label = row["label"]
        if label.startswith("rp_"):
            assert label[3:] in advice
            advice[label[3:]] = row[arm]
        else:
            i, k = map(int, label.split("-"))
            persistence[i][k] = row[arm]
    return persistence, advice


def report(rows):
    require = {t: n for t, n in zip(TRACKS, (126, 106, 21), strict=True)}
    old = extension()
    assert len(rows) == len({r["label"] for r in rows}) == 20
    control, checks = apply_rows(rows, "repeat")
    totals = {}
    for tag, (table, answers) in (("prior", prior()), ("repeat", (control, checks)),
                                  ("support", apply_rows(rows, "support"))):
        tracks = {}
        for t in TRACKS:
            ids = [i for i in old if old[i]["track"] == t]
            vals = [int(passed(t, table[i])) for i in ids]
            ds = [v - passed(t, control[i]) for i, v in zip(ids, vals, strict=True)]
            tracks[t] = dict(hits=sum(vals), n=len(vals), gains=ds.count(1), losses=ds.count(-1))
        avg = sum(tracks[t]["hits"] / tracks[t]["n"] for t in TRACKS) * 100 / 3
        stats = {f: sum(r[f] for r in answers.values()) for f in FIELDS}
        totals[tag] = dict(**tracks, mean=round(avg, 4), advice=stats)
    want = totals["support"]
    ok = (all(want[t]["hits"] >= n for t, n in require.items())
          and want["mean"] > max(totals[t]["mean"] for t in ("prior", "repeat"))
          and want["advice"]["Macro"] >= 45 and want["advice"]["Micro"] >= 95
          and want["advice"]["Judge"] <= 65 and want["advice"]["UPB"] <= 31)
    return dict(version=LOCK, totals=totals, advance=ok, changes=rows)


def main(args):
    local = local_client(args.out)
    jobs, tasks, counts = {}, {}, Counter()
    for key, task, sources, ref in cohort(args.root.resolve(), args.assets):
        prior_packet, new, _ = compile_policy(local, key, task, sources)
        if new == prior_packet:
            continue
        label = key.split("/")[-1] if not key.startswith("rp/") else key.replace("/", "_")
        assert label not in tasks
        counts["rp" if key.startswith("rp/") else ref["track"]] += 1
        tasks[label] = dict(repeat=prior_packet, support=new), ref
        jobs[label] = b.fill.sha([LOCK, label, tasks[label]])
    print(LOCK, dict(counts), flush=True)
    assert counts == {TRACKS[0]: 10, TRACKS[2]: 7, "rp": 3}

    def execute(client, label):
        packets, ref = tasks[label]
        result = {}
        for arm, packet in packets.items():
            instruction, view = action.writer(packet, "use")
            answer = ask(client, f"{NAME}/{label}/{arm}", "Write-exclusion", wire(instruction, view, 8192))
            if label.startswith("rp_"):
                scores = grade(ref, answer, args.assets, client)
                assert None not in scores.values()
            else:
                scores = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                                   lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
            result[arm] = dict(packet=b.fill.sha(view), answer=b.fill.sha(answer), scores=scores)
        return result

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        rows = []
        for label, digest in sorted(jobs.items()):
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            assert row["input"] == digest
            rows.append(dict(label=label, repeat=row["repeat"]["scores"], support=row["support"]["scores"]))
        info = report(rows)
        print(info["advance"], info["totals"])
        if args.save:
            b.fill.save(args.save, info)


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
