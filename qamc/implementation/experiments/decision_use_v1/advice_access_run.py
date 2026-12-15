"""Apply the same post-draft action to all candidate advice inputs that permit it."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import unified_grading_run as source
import unified_grading_results as baseline
import assignment_controller as control
import editor_access_run as policies
from confirmation_results import require
from paired_jobs import b, FINGERPRINT, local_client, options, run_jobs
from routing_check import advice_cases
from soft_recovery import retry_writer
from support_results import load

NAME = "editor-advice-1"
LOCK = b.fill.sha([source.LOCK, policies.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                               for f in (__file__, control.__file__)]])


def prepare(args):
    require(source.LOCK == baseline.LOCK and b.fill.ACTIVE == baseline.SOURCE, "Different source policy")
    cache = local_client(args.out)
    answers = source.prepare(args)
    roster, base, paths = baseline.recover()
    readings = load("priority")
    stages = dict(frontier=source.second.prior, exception=source.second, completion=source.completion)
    index = {row["label"]:row for row in roster}
    expected = {k[3:] for k in load("assign_screen") if k.startswith("rp_")}
    visible, jobs = set(), {}
    counts = Counter()
    for k, task, records, ref in advice_cases(args.assets / "rp.zip"):
        action = control.core.action(task, records)
        counts[action] += 1
        if action != "compile":
            r = index[k]
            client = stages[r["wave"]].Fresh(cache)
            state = control.Incumbent(**readings[k]) if k in readings else control.Incumbent()
            spec = control.plan(client, k, task, records, state)
            require(spec.view is None and (spec.writer is not None) == r["changed"],
                    "Unexpected specialist action")
            if spec.writer is not None:
                suffix = "/writer" if r["wave"] == "frontier" else "/write"
                draft = retry_writer(client, k + suffix, "Write-exclusion", spec.writer)
                require(draft == answers[k + "_candidate"][1], "Wrong specialist response")
            continue
        spec = control.plan(source.run.Scope(cache, cache), k, task, records, control.Incumbent())
        receipt = json.loads((args.out / source.run.NAME / (k + ".json")).read_bytes())
        require(paths[k] == "general" and b.fill.sha(spec.writer) == receipt["request"],
                "Unmatched general request")
        q, draft = answers[k + "_candidate"]
        require(q == ref and b.fill.sha(draft) == receipt["answer"], "Wrong reference or draft")
        if control.needs_belief_check(spec, records):
            jobs[k] = (spec, records, draft, base[k]["candidate"], ref)
        else:
            require(control.review(cache, k, spec, records, draft) == control.Revision("keep"),
                    "A personal intervention needs evaluation")
            visible.add(k)
    require(visible == expected and len(jobs) == 28 and sum(counts.values()) == 600,
            "Incomplete advice review")
    hashes = {k:b.fill.sha([LOCK, k, vars(jobs[k][0]), jobs[k][1:]]) for k in
              sorted(jobs, key=lambda k:b.fill.sha([NAME, k]))}
    print(LOCK, b.fill.sha(hashes), counts, len(jobs), flush=True)
    return jobs, hashes


def evaluate(c, k, trial, assets):
    plan, records, draft, rating, ref = trial
    slot = NAME + "/" + k
    step = control.review(c, slot, plan, records, draft)
    outputs = {"draft": draft}
    for mode in sorted(("editor", "specific"), key=lambda a:b.fill.sha([slot, a])):
        req = getattr(step, mode)
        outputs[mode] = retry_writer(c, slot + "/writer", "Write-exclusion", req) if req else draft
        require(outputs[mode].strip(), "Empty revision")
    cache = {draft: rating}
    for text in sorted(set(outputs.values()) - {draft}, key=lambda t:b.fill.sha([slot, "grade", t])):
        grade = source.run.advice.grade(ref, text, assets, c)
        require(None not in grade.values(), "Incomplete grade")
        cache[text] = grade
    return dict(path=step.path, invalid=step.invalid, authorized=step.editor is not None,
                answers={a:b.fill.sha(v) for a, v in outputs.items()},
                groups={a:list(cache).index(v) for a, v in outputs.items()},
                scores={a:cache[v] for a, v in outputs.items()})


def main(args):
    cases, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, cases[k], args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for k, h in jobs.items():
            r = json.loads((args.out / NAME / (k + ".json")).read_bytes())
            require(r.pop("policy") == FINGERPRINT and r.pop("input") == h, "Advice receipt drift")
            r.pop("answers")
            rows[k] = r
        print(Counter((r["path"], r["authorized"], r["invalid"]) for r in rows.values()))
        b.fill.save(args.save, dict(version=LOCK, rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
