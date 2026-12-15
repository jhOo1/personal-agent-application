"""Give a writer items to consider while withholding the tastes used in search."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
import os

import unified_run as integrated
from qamc import proposal_use as rule
from paired_jobs import b, ask, local_client, options, run_jobs, FINGERPRINT, wire, validated
from confirmation_results import TRACKS, require
from soft_recovery import retry_writer

NAME = "discovery-advice-1"
SEARCH = ("neutral", "personal")
ARMS = ("repeat", "withdraw", *SEARCH)
LOCK = b.fill.sha([integrated.LOCK, *[
    sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (rule.__file__, __file__)]])


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    cache = local_client(args.out)
    trials, counts, seen, questions = {}, Counter(), Counter(), set()
    inputs = integrated.policy.checks.authority.assignments(args.root.resolve(), args.assets)
    for key, task, sources, ref in inputs:
        if key.startswith("rp/"):
            client, name, key, kind = integrated.Scope(cache, cache), key.replace("/", "_"), key[3:], "advice"
        else:
            client, name, kind = cache, key.split("/")[-1], ref["track"]
        seen[kind] += 1
        prompt, view = integrated.policy.general(client, key, task, sources)
        if not rule.targets(view)[0]:
            continue
        if kind == "advice":
            questions.add(task["query"])
        counts[kind] += 1
        require(name not in trials, "Duplicate intervention")
        trials[name] = (prompt, view, ref)
    require([seen[t] for t in (*TRACKS, "advice")] == [582, 570, 94, 52] and
            [counts[t] for t in (*TRACKS, "advice")] == [10, 0, 21, 6] and
            len(questions) == 1, "Cohort changed")
    jobs = {k: b.fill.sha([LOCK, k, trials[k]]) for k in sorted(trials, key=lambda x: b.fill.sha([NAME, x]))}
    print(LOCK, b.fill.sha(jobs), counts, flush=True)
    return trials, jobs


def proposal(c, slot, spec):
    # Exactly one proposal call per condition. Reject invalid lists without resampling.
    try:
        raw = ask(c, slot, "Propose", wire(*spec, 4096))
        return rule.parse(spec, raw)
    except (ValueError, TypeError, KeyError):
        return None


def evaluate(c, key, case, assets):
    prompt, view, ref = case
    slot = NAME + "/" + key
    proposals = {a: proposal(c, slot + "/offer", rule.inquiry(view, a))
                 for a in sorted(SEARCH, key=lambda name: b.fill.sha([slot, name]))}
    outcome, texts, inputs = {}, {}, {}
    for arm in sorted(ARMS, key=lambda name: b.fill.sha([slot, name, "write"])):
        req = wire(*rule.project(prompt, view, arm, proposals.get(arm)), 8192)
        digest = inputs[arm] = b.fill.sha(req)
        if digest not in texts:
            texts[digest] = retry_writer(c, slot + "/writer", "Write-exclusion", req)

    class Grader:
        def ask(self, part, stage, req):
            return c.ask(NAME + "/" + part, stage, req)

    for digest, answer in texts.items():
        if key.startswith("rp_"):
            result = integrated.advice.grade(ref, answer, assets, Grader())
            require(None not in result.values(), "Missing advice grade")
        else:
            result = validated(c, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                               lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
        outcome[digest] = result
    dropped, focus = rule.targets(view)
    require(dropped.isdisjoint(rule.sources(rule.project(prompt, view, "withdraw")[1])),
            "A targeted source remained in the writer packet")
    return dict(answers={a: b.fill.sha(texts[h]) for a, h in inputs.items()},
                scores={a: outcome[h] for a, h in inputs.items()},
                valid={a: v is not None for a, v in proposals.items()},
                matched=inputs["personal"] == inputs["neutral"], dropped=len(dropped), foci=len(focus))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    trials, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, trials[k], args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, expected in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(row.pop("policy") == FINGERPRINT and row.pop("input") == expected, "Stale case")
            row.pop("answers")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
