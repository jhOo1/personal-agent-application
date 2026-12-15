"""Repeat the entire commission workflow and grade both waves under three judges."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import commission_run as old
import commission_gate as gate
from paired_jobs import b, FINGERPRINT, local_client, wire, run_jobs, validated, options
from soft_recovery import retry_writer
from confirmation_results import require
from support_results import load

NAME = "commission-veto-1"
JUDGES = ("glm-5.3-flash", "deepseek-flash")
WRITER = "qwen3.8-flash-next"
LOCK = b.fill.sha([old.LOCK, JUDGES, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                          for f in (gate.__file__, __file__)]])


class Fresh:
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, req):
        return self.client.ask(NAME + "/" + slot, stage, req)


def deliveries(client, key, case):
    task, history, _ = case
    reader = old.Reader(client, key)
    system, view = old.u.general(reader, key, task, history)
    assigned = wire(system, view, 8192)
    replacement = gate.request(reader, key, task, history)
    require(replacement is None or replacement == assigned, "Inconsistent writer request")
    result = {}
    for a in sorted(("repeat", "assigned"), key=lambda a: b.fill.sha([NAME, a, key])):
        if a == "repeat":
            result[a] = old.full.advice.control(client, old.NAME + "/" + key, task, history)[0]
        else:
            result[a] = retry_writer(client, old.NAME + "/" + key + "/writer", "Write-exclusion", assigned)
    return result, replacement is not None


def score(c, phase, ref, texts):
    return {arm: validated(c, phase + "/grade", "PersistJudge", b.wires.judge_wire(ref, text),
                           lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
            for arm, text in texts.items()}


def answer_hashes(answers):
    return {a: b.fill.sha(t) for a, t in answers.items()}


def fresh(c, key, case):
    require(b.fill.ACTIVE == WRITER, "Wrong generation model")
    texts, veto = deliveries(Fresh(c), key, case)
    return dict(veto=veto, scores=score(c, NAME, case[2], texts), answers=answer_hashes(texts))


def check_original(args, cache, trials, prior):
    baseline = load("commission")["rows"]
    recovered = {}
    for key, case in trials.items():
        texts, veto = deliveries(cache, key, case)
        row = json.loads((args.out / old.NAME / (key + ".json")).read_bytes())
        require(row["input"] == prior[key] and row["policy"] == FINGERPRINT and
                row["scores"] == baseline[key]["scores"] and veto == baseline[key]["same"]["blank"]
                and all(row["answers"][a] == b.fill.sha(t) for a,t in texts.items()),
                "Original writer changed")
        recovered[key] = texts
    return recovered


def recover_new(args, cache, jobs, trials):
    out, texts = {}, {}
    for key, tag in jobs.items():
        answers, veto = deliveries(Fresh(cache), key, trials[key])
        row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
        require(row.pop("input") == tag and row.pop("policy") == FINGERPRINT and row["veto"] == veto
                and row.pop("answers") == answer_hashes(answers), "Replication mismatch")
        texts[key] = answers
        out[key] = row
    return out, texts


def second_opinion(args, records, judge):
    phase = NAME + "-" + judge
    jobs = {k: b.fill.sha([LOCK, judge, k, records[k]])
            for k in sorted(records, key=lambda x: b.fill.sha([phase, x]))}

    def regrade(client, key):
        ref, texts = records[key]
        return dict(judge=judge, scores=score(client, phase, ref, texts))

    with patch.object(b.fill, "ACTIVE", judge):
        run_jobs(args, phase, jobs, regrade)
    out = {}
    for k, digest in jobs.items():
        r = json.loads((args.out / phase / (k + ".json")).read_bytes())
        require(r["policy"] == FINGERPRINT and r["input"] == digest and r["judge"] == judge, "Grade drift")
        out[k] = r["scores"]
    return out


def run(args):
    b.fill.bridges(args.root.resolve())
    cases, previous = old.prepare(args.root)
    cache = local_client(args.out)
    initial = check_original(args, cache, cases, previous)
    jobs = {k: b.fill.sha([LOCK, k, cases[k]])
            for k in sorted(cases, key=lambda x: b.fill.sha([NAME, x]))}
    print(LOCK, b.fill.sha(sorted(jobs)), flush=True)
    run_jobs(args, NAME, jobs, lambda c, k: fresh(c, k, cases[k]))
    if not (args.live or args.replay):
        return
    rows, new = recover_new(args, cache, jobs, cases)
    records = {wave+"_"+k: (cases[k][2], text) for wave,data in (("old", initial), ("new", new))
               for k,text in data.items()}
    other = {judge:second_opinion(args, records, judge) for judge in JUDGES}
    if args.save:
        b.fill.save(args.save, dict(version=LOCK, rows=rows, other=other))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    run(p.parse_args())
