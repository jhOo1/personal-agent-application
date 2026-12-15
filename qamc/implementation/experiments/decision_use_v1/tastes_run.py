"""Test how a weakly supported taste may shape an option and its ranking."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os

import unified_run as full
import paired_tastes as sample
from paired_jobs import ask, b, options, run_jobs, validated, FINGERPRINT, local_client, wire
from confirmation_results import require
from soft_recovery import retry_writer
from support_results import load
from qamc import taste_priority as policy
import runtime_core as core
from serve_candidate import PROMPTS

u = full.policy
NAME = sample.NAME
DIGEST = "bbbc2b4410942c59dd43993b86918e8571c1812d1138f965543a08f08bdb85a6"
ARMS = ("repeat", "first", "priority")
LOCK = b.fill.sha([full.LOCK, DIGEST, PROMPTS["IPE"], *[
    sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (policy.__file__, sample.__file__, __file__)]])


class Scoped:
    def __init__(self, client, key):
        self.client = client
        self.prefix = NAME + "/" + key + "/"

    def ask(self, slot, stage, request):
        return self.client.ask(self.prefix + slot, stage, request)


def alternatives(c, task, history, system, view):
    eligible = policy.targets(view)[0]
    order = None
    if eligible:
        public = core.public(task, history)
        text = ask(c, "order", "IPE", core.text_request(PROMPTS["IPE"], public.payload()))
        try:
            order = core.rankings(public, core.parse_object(text))
        except (TypeError, ValueError, KeyError):
            pass
    specs = {a: wire(system, policy.project(view, order, a), 8192) for a in ARMS}
    priorities = Counter(order[s] for s in eligible) if order else {}
    info = dict(compete=len(eligible), ranks=dict(priorities), invalid=bool(eligible and not order))
    return specs, info


def write(c, specs):
    generated, labels = {}, {}
    for a in sorted(specs, key=lambda a: b.fill.sha([c.prefix, a])):
        req = specs[a]
        digest = b.fill.sha(req)
        if digest not in generated:
            generated[digest] = retry_writer(c, "writer", "Write-exclusion", req)
        labels[a] = digest
    return {a: generated[labels[a]] for a in specs}


def new_pair(client, key, pair, assets):
    deliveries = []
    stats = []
    for task, records, _ in pair:
        token = b.fill.sha([key, task, records])[:20]
        scope = Scoped(client, token)
        old, _ = full.advice.control(scope, token, task, records)
        system, view = u.general(scope, token, task, records)
        specs, info = alternatives(scope, task, records, system, view)
        blank = policy.retain(view, set())
        require(not policy.sources(blank), "Unexpected blank")
        specs["blank"] = wire(system, blank, 8192)
        info["active"] = bool(policy.sources(view))
        info["priority_active"] = bool(policy.sources(json.loads(specs["priority"]["messages"][1]["content"])))
        answers = write(scope, specs)
        deliveries.append(dict(answers, v41=old))
        stats.append(info)
    # Both answers are fixed before either profile's grading fields are accessed.
    grader = Scoped(client, "grade")
    for idx, answers in enumerate(deliveries):
        same = {a: full.advice.grade(pair[idx][2], text, assets, grader) for a, text in answers.items()}
        other = {a: full.advice.grade(pair[1-idx][2], answers[a], assets, grader)
                 for a in ("blank", "priority")}
        require(all(None not in g.values() for g in [*same.values(), *other.values()]),
                "Incomplete advice grade")
        stats[idx].update(scores=same, other=other)
    return dict(paired=stats, answers=[{a: b.fill.sha(t) for a, t in group.items()} for group in deliveries])


def studied(client, key, case, assets):
    task, records, system, view, ref = case
    c = Scoped(client, key)
    specs, result = alternatives(c, task, records, system, view)
    require(result["compete"] >= 2, "Missing competing preference")
    answers = write(c, specs)
    grader = Scoped(client, "grade")
    grades = {}
    for a, text in answers.items():
        if key.startswith("rp_"):
            grades[a] = full.advice.grade(ref, text, assets, grader)
            require(None not in grades[a].values(), "Missing advice grade")
        else:
            grades[a] = validated(grader, "persist", "PersistJudge", b.wires.judge_wire(ref, text),
                                  lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
    return dict(**result, scores=grades, answers={a: b.fill.sha(t) for a, t in answers.items()})

def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    pairs, manifest = sample.prepare(args.assets / "rp.zip")
    require(len(pairs) == 23 and sample.digest(pairs) == DIGEST, "Different new questions")
    cases = {"q_" + k: v for k, v in pairs.items()}
    for pair in pairs.values():
        require(pair[0][0] == pair[1][0], "Different assignments")
        for task, history, ref in pair:
            require(set(task) == {"query", "current_context", "facts"} and
                    all(set(m) == {"memory_id", "text"} for m in history), "Private input")
            sample.rpe.figure14_wire(ref, "dry", args.assets / "mgen_evaluator.tex")
    cache = local_client(args.out)
    panel = load("proposal")["rows"]
    for key, task, history, ref in u.checks.authority.assignments(args.root.resolve(), args.assets):
        if key.startswith("rp/"):
            client, label, key = full.Scope(cache, cache), key.replace("/", "_"), key[3:]
        else:
            client, label = cache, key.split("/")[-1]
        if label not in panel:
            continue
        system, view = u.general(client, key, task, history)
        require(len(policy.targets(view)[0]) == panel[label]["dropped"], "Changed preference set")
        cases[label] = task, history, system, view, ref
    require(len(cases) == 60 and set(panel) <= set(cases), "Missing development position")
    jobs = {k: b.fill.sha([LOCK, k, cases[k]]) for k in sorted(cases, key=lambda k: b.fill.sha([NAME, k]))}
    print(LOCK, b.fill.sha(sorted(jobs)), sample.digest(manifest), flush=True)
    return cases, jobs


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    cases, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: (new_pair if k.startswith("q_") else studied)(
        c, k, cases[k], args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, expected in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(row.pop("policy") == FINGERPRINT and row.pop("input") == expected, "Stale case")
            row.pop("answers")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
