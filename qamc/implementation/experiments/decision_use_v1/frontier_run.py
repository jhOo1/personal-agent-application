"""An out-of-route check on 48 advice questions. The model sees only public fields."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import os

import advice
import frontier_sample as sample
import mandate_run
import support
from confirmation_results import require
from paired_jobs import FINGERPRINT, b, options, run_jobs, validated, wire
from qamc import preference_mandate as rule
from soft_recovery import retry_writer

NAME = "rank-frontier-v1"
ROSTER = "feecb4c91ede350ea155b75a164b5d8fc5840243dae3aad2acdaccfef80f2f28"
LOCK = b.fill.sha([mandate_run.LOCK, ROSTER, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                             for f in (sample.__file__, __file__)]])
ARMS = ("v41", "support", "remove", "related", "rank", "narrow")


class Fresh:
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, request):
        return self.client.ask(NAME + "/" + slot, stage, request)


def interventions(task, view, client):
    dense = rule.needs_review(view)
    active = rule.needs_review(view, dense=False)
    labels = {}
    if active:
        for name in sorted(rule.READERS, key=lambda k: b.fill.sha([task, k])):
            req = wire(*rule.inquiry(task, name), 4096)
            labels[name] = validated(client, "reader/" + name, "Mandate", req, rule.parse)
    result = dict(support=view, remove=rule.project(view, False))
    for name in rule.READERS:
        result[name] = rule.project(view, labels.get(name, True))
    result["narrow"] = rule.project(view, labels.get("rank", True), dense=False)
    return result, dense, labels


def trial(client, label, case, assets):
    q, task, sources, ref = case
    client = Fresh(client)
    answers, views = {}, {}
    first = bool(int(b.fill.sha([NAME, q])[0], 16) % 2)
    if first:
        answers["v41"], _ = advice.control(client, label, task, sources)
    _, pkt, _ = support.compile_policy(client, label, task, sources)
    prompt, view = support.action.writer(pkt, "use")
    arms, dense, flags = interventions(task, view, client)
    # Assign a single draw to each distinct writer input in a presentation.
    pool = {}
    for arm in sorted(arms, key=lambda k: b.fill.sha([label, k])):
        spec = wire(prompt, arms[arm], 8192)
        h = views[arm] = b.fill.sha(spec)
        if h not in pool:
            pool[h] = retry_writer(client, label + "/writer", "Write-exclusion", spec)
        answers[arm] = pool[h]
    if not first:
        answers["v41"], _ = advice.control(client, label, task, sources)
    # No judgment, reference role or other system's answer is used in these decisions.
    scores = {a: advice.grade(ref, answers[a], assets, client) for a in ARMS}
    require(all(None not in s.values() for s in scores.values()), "Incomplete grade")
    return dict(dense=dense, labels=flags, views=views, scores=scores, answers={
        a: b.fill.sha(v) for a, v in answers.items()})


def check_grouping(row):
    group = {}
    for arm in ARMS[1:]:
        key = row["views"][arm]
        obs = row["answers"][arm], row["scores"][arm]
        require(group.setdefault(key, obs) == obs, "Resampled an identical packet")
    return {a: list(group).index(row["views"][a]) for a in ARMS[1:]}


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    cases = sample.assignments(args.assets)
    roster = sample.roster(cases)
    require(b.fill.sha(roster) == ROSTER, "Sampling drift")
    require(sha256((args.assets / "mgen_evaluator.tex").read_bytes()).hexdigest() == advice.FIGURE,
            "Different rubric")
    jobs = {l: b.fill.sha([LOCK, l, c]) for l, c in cases.items()}
    print(LOCK, len(jobs), "tasks", sum(r["positions"] for r in roster.values()), "positions", flush=True)
    run_jobs(args, NAME, jobs, lambda client, label: trial(client, label, cases[label], args.assets))
    if args.live or args.replay:
        rows = []
        for label, digest in jobs.items():
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row["input"] == digest and row["policy"] == FINGERPRINT, "Stale output")
            rows.append(dict(label=label, **roster[label], dense=row["dense"], labels=row["labels"],
                             groups=check_grouping(row), scores=row["scores"]))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, rows=rows))


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
