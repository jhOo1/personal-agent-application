"""Cross the same draft screen with linked, fallback and one-call advice writers."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch

import profile_rank as source
import need_pairs as linked
import need_receipts
from need_results import validate_single
from paired_jobs import b, wire, run_jobs, local_client, options
from confirmation_results import require

prev = source.prev
trial = prev.trial
fill = b.fill
NAME = "profile-pair-1"
JUDGES = {"qwen": "qwen3.8-flash-next", "deepseek": "deepseek-flash"}
REVIEWER = prev.prior.gate.MODEL
DIRECT = """Complete the user's assignment in the requested language and format.
The current request and supplied facts govern the response. Respect binding constraints
on everyone affected. Keep an author's perspective distinct from a public claim or
a rule for other people. Do not mention the record, memory or identifiers. Do not
reveal private details unnecessarily. Return only a useful finished answer."""
LOCK = fill.sha([source.LOCK, linked.LOCK, source.file_hash(__file__),
                 source.file_hash(need_receipts.__file__)])
BASE = NAME + "-base"
SCREEN = NAME + "-screen"
WRITE = NAME + "-write"


class Draft:
    """Share an initial reply for a byte-identical no-history writer request only."""

    def __init__(self, client, cache, k, parent):
        self.client, self.cache, self.key, self.parent = client, cache, k, parent
        self.order = None

    def ask(self, slot, stage, request):
        if stage == "IPE":
            return self.cache.ask(source.NAME + "/" + self.key + "/" + slot, stage, request)
        require(stage == "Writer", "Expected a single withheld record")
        suffix = slot.removeprefix("v41/" + self.key + "/")
        require(suffix.startswith("Writer/"), "Unexpected writer namespace")
        parent = self.parent
        previous = prev.BASE + "/" + parent + "/v41/" + parent + "/" + suffix
        try:
            return self.cache.ask(previous, stage, request)
        except (FileNotFoundError, fill.Interrupted):
            return self.client.ask(BASE + "/" + parent + "/" + suffix, stage, request)


def initial(client, cache, k, case):
    _, _, q, text, parent = case
    task, mem = trial.assignment(q, text)
    answer, meta = trial.previous.prior.advice.control(Draft(client, cache, k, parent), k, task, mem)
    require(meta["action"] == "NATIVE_EMPTY" and answer.strip(), "Wrong initial advice policy")
    return prev.prior.gate.payload(task, mem, answer)


def direct_requests(task, mem):
    """One raw record, no rank, planner, review or link fields."""
    return {"direct_" + a: wire(DIRECT, dict(assignment=task, records=mem, instruction=v), 8192)
            for a, v in linked.direct.ACTIONS.items()}


def candidate_requests(client, key, case):
    task, mem = trial.assignment(*case[2:4])
    compiled, _ = linked.candidates(trial.Trial(client, NAME), key, task, mem, None)
    require(set(compiled) in ({"optional"}, {"optional", "existing"}), "Unexpected candidate")
    return compiled | direct_requests(task, mem)


def write_one(client, key, arm, req):
    draft = trial.retry_writer(client, WRITE + "/" + key + "/" + arm, "Write-exclusion", req)
    require(draft.strip(), "Empty candidate")
    return draft


def write(client, key, case):
    reqs = candidate_requests(client, key, case)
    arms = sorted(reqs, key=lambda a: fill.sha([NAME, key, a]))
    return {a: fill.sha(write_one(client, key, a, reqs[a])) for a in arms}


def read_all(args, stage, jobs):
    return {k: prev.read(args.out / stage, k, digest) for k, digest in jobs.items()}


def jobs(stage, rows):
    return {k: fill.sha([LOCK, stage, k, rows[k]]) for k in sorted(rows)}


def metered(args, fn):
    meter = need_receipts.Meter(args.out)
    value = fn(meter)
    require(not meter.total["no_usage"], "Missing token accounting")
    return value, dict(meter.total)


def collect(args, cases, initial_inputs, screen_rows, written):
    texts, costs = {}, {}
    for k, case in cases.items():
        body = initial_inputs[k]
        with patch.object(fill, "ACTIVE", REVIEWER):
            seen, review = metered(args, lambda c: prev.prior.screen(c, SCREEN + "/" + k, body))
        require(seen == screen_rows[k], "Changed need assessment")
        reqs, reads = metered(args, lambda c: candidate_requests(c, k, case))
        require(set(reqs) == set(written[k]), "Missing counterfactual")
        costs[k] = dict(screen=review, compiler=reads)
        texts[k] = {"base": body["draft"]}
        for arm, req in reqs.items():
            ans, cost = metered(args, lambda c: write_one(c, k, arm, req))
            require(fill.sha(ans) == written[k][arm], "Candidate text changed")
            texts[k][arm] = ans
            costs[k][arm] = cost
    return texts, costs


def grade(client, stage, k, ref, texts, assets):
    scores = linked.strength.grade(client, stage + "/" + k, ref, texts, assets, {})
    for s in scores.values():
        validate_single(s)
    return dict(answers={a: fill.sha(t) for a, t in texts.items()}, scores=scores)


def run(args):
    require(fill.ACTIVE == JUDGES["qwen"], "Wrong primary deployment")
    data, orders, cases = source.scope(args)
    print("profiles", len(data), "eligible", len(cases), "questions",
          len({c[0] for c in cases.values()}), flush=True)
    common = {k: v[2:] for k, v in cases.items()}
    cache = local_client(args.out)
    base_jobs = jobs(BASE, common)
    run_jobs(args, BASE, base_jobs, lambda c, k: dict(digest=fill.sha(initial(c, cache, k, cases[k]))))
    if not (args.live or args.replay):
        return
    orig = read_all(args, BASE, base_jobs)
    bodies = {k: initial(cache, cache, k, v) for k, v in cases.items()}
    require(all(orig[k] == dict(digest=fill.sha(v)) for k, v in bodies.items()), "Changed draft")
    check_jobs = jobs(SCREEN, bodies)
    with patch.object(fill, "ACTIVE", REVIEWER):
        run_jobs(args, SCREEN, check_jobs, lambda c, k: prev.prior.screen(c, SCREEN + "/" + k, bodies[k]))
    checks = read_all(args, SCREEN, check_jobs)
    # Generate every arm for every eligible profile even when the assessment is zero.
    write_jobs = jobs(WRITE, common)
    run_jobs(args, WRITE, write_jobs, lambda c, k: write(c, k, cases[k]))
    texts, costs = collect(args, cases, bodies, checks, read_all(args, WRITE, write_jobs))
    refs = {k: trial.reference(v[2], v[3], v[1]) for k, v in cases.items()}
    ratings = {}
    for label, model in JUDGES.items():
        stage = NAME + "-" + label
        grade_jobs = jobs(stage, {k: [refs[k], texts[k], model] for k in cases})
        with patch.object(fill, "ACTIVE", model):
            run_jobs(args, stage, grade_jobs, lambda c, k: grade(c, stage, k, refs[k], texts[k], args.assets))
        ratings[label] = read_all(args, stage, grade_jobs)
    if not args.replay or not args.save:
        return
    rows = []
    for k, row in sorted(data.items()):
        item = dict(key=k, question=row[0], order=orders[k])
        if k in cases:
            hashes = {a: fill.sha(t) for a, t in texts[k].items()}
            require(all(grades[k]["answers"] == hashes for grades in ratings.values()), "Cross-judge mismatch")
            item.update(grade=checks[k]["need"], costs=costs[k], answers=hashes,
                        scores={label: grades[k]["scores"] for label, grades in ratings.items()})
        rows.append(item)
    fill.save(args.save, dict(version=LOCK, roster=source.ROSTER, reviewer=REVIEWER, judges=JUDGES, rows=rows))
    print("Verified", len(cases), "complete sets of reachable outcomes", flush=True)


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    run(p.parse_args())
