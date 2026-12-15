"""Hold delegated-writing inputs fixed while varying two decision checks."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import commission_run as base
from paired_jobs import b, options, FINGERPRINT, wire, validated, run_jobs, local_client
from confirmation_results import require
from soft_recovery import retry_writer
from qamc import message_decisions as rule

NAME = "message-effects-1"
ARMS = ("repeat", "outlook", "consequence", "both")
LOCK = b.fill.sha([base.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                              for f in (rule.__file__, __file__)]])


def variants(system, view):
    return {a: wire(*rule.writer(system, view, outlook=a in ("outlook", "both"),
                                 consequence=a in ("consequence", "both")), 8192) for a in ARMS}


def prepare(args):
    cache = local_client(args.out)
    trials, old = base.prepare(args.root)
    cases = {}
    for key, (task, records, ref) in trials.items():
        system, views = base.packets(cache, key, task, records)
        case = variants(system, views["assigned"])
        require(len({b.fill.sha(x) for x in case.values()}) == 4 and
                len({x["messages"][1]["content"] for x in case.values()}) == 1,
                "Unmatched evidence")
        # Recover the original writer receipt from the exact prompt without calling a model.
        text = retry_writer(cache, base.NAME + "/" + key + "/writer", "Write-exclusion", case["repeat"])
        path = args.out / base.NAME / (key + ".json")
        prior = json.loads(path.read_bytes())
        require(prior["input"] == old[key] and prior["answers"]["assigned"] == b.fill.sha(text),
                "Prior assigned input changed")
        cases[key] = (case, ref)
    jobs = {k: b.fill.sha([LOCK, k, cases[k]]) for k in sorted(cases, key=lambda k: b.fill.sha([k, NAME]))}
    print(LOCK, b.fill.sha(sorted(jobs)), flush=True)
    return cases, jobs


def evaluate(client, key, case):
    variants_, ref = case
    answers, scores = {}, {}
    for a in sorted(ARMS, key=lambda a: b.fill.sha([NAME, key, a])):
        answers[a] = retry_writer(client, NAME + "/" + key + "/writer", "Write-exclusion", variants_[a])
    for a, text in answers.items():
        scores[a] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, text),
                              lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
    return dict(scores=scores, answers={a: b.fill.sha(t) for a, t in answers.items()})


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    cases, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, cases[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, expected in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(row.pop("policy") == FINGERPRINT and row.pop("input") == expected, "Stale case")
            row.pop("answers")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
