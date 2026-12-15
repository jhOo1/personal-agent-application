"""Fresh paired draw. Cross question specificity with a reviewer's private belief."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import role_edit_run as previous
from confirmation_results import require
from paired_jobs import b, FINGERPRINT, local_client, options, run_jobs, validated, wire
from qamc import editor_scope
from soft_recovery import retry_writer
from support_results import load

NAME = "editor-access-1"
ARMS = {"personal": ("existing", "flat", "bound"),
        "check": ("generic", "visible", "focused", "reported")}
OLD = "9e1397e53a991a020a08355fcb75b8702a116e8def28c6995b24fa7ee197af03"
OLD_INPUT = "d7e6db76e3ef619c1d0afb2b561cff3c5d7159c69b8c1f60d43b93807c3b3791"
LOCK = b.fill.sha([OLD, FINGERPRINT, *[sha256(Path(f).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest() for f in (__file__, editor_scope.__file__)]])


def inputs(client, k, case, path):
    view, h, draft, _, concern = case
    if path == "check":
        answer = editor_scope.edit(*case, authorized=True)
        require(answer is not None, "No public check")
        sys, body = answer
        return "generic", wire(sys, body, 8192), wire(
            sys, dict(body, private_statement=concern["quote"]), 8192)
    require(path == "personal", "Bad path")
    run = previous.trial.personal
    slot = run.NAME + "/" + k
    links = run.prior.read(client, slot, view, h, draft, "participant")
    info = run.rule.scope.audit(view, links)
    witness = (run.prior.witness(client, slot, view, h)
               if info["closed"] and info["missing"] else None)
    answer = editor_scope.edit(*case, corrections=links, witness=witness)
    require(answer is not None, "Missing personal intervention")
    return "flat", wire(*answer, 8192), None


def prepare(args):
    require(previous.LOCK == OLD and b.fill.ACTIVE == "qwen3.8-flash-next", "Base policy drift")
    audit = load("router_audit")
    require(audit["lock"] == previous.trial.LOCK, "Changed reviewer")
    roster, _, _ = previous.trial.drafts(args)
    client = local_client(args.out)
    old, trials = {}, {}
    for k, path in audit["assignments"].items():
        branch, case, score, ref = roster[k]
        require(branch == path, "Different action")
        reqs = previous.inputs(client, k, case, path)
        trial = (path, reqs, case[2], score, ref)
        old[k] = b.fill.sha([OLD, k, trial])
        name, base, exposed = inputs(client, k, case, path)
        require(base == reqs[name], "Simplified editor mismatch")
        if exposed:
            reqs["visible"] = exposed
            for a, z in (("generic", "visible"), ("focused", "reported")):
                msg = reqs[z]["messages"]
                row = json.loads(msg[1]["content"])
                require(row.pop("private_statement") == case[4]["quote"] and
                        wire(msg[0]["content"], row, 8192) == reqs[a], "Visibility mismatch")
        require(set(reqs) == set(ARMS[path]) and all(
            json.loads(w["messages"][1]["content"])["draft"] == case[2] for w in reqs.values()),
            "Original draft drift")
        trials[k] = trial
    require(b.fill.sha(old) == OLD_INPUT, "Cohort or editorial requests changed")
    counts = Counter(t[0] for t in trials.values())
    distinct = sum(len({b.fill.sha(w) for w in t[1].values()}) for t in trials.values())
    require(counts == dict(personal=27, check=133) and distinct == 608, "Screen mismatch")
    jobs = {k: b.fill.sha([LOCK, k, trials[k]]) for k in sorted(trials, key=lambda k: b.fill.sha([NAME, k]))}
    print(LOCK, b.fill.sha(jobs), counts, distinct, flush=True)
    return trials, jobs


def evaluate(client, key, trial):
    path, reqs, draft, rating, ref = trial
    slot = NAME + "/" + key
    unique = {b.fill.sha(v): v for v in reqs.values()}
    samples = {}
    for tag in sorted(unique, key=lambda h: b.fill.sha([slot, "write", h])):
        result = retry_writer(client, slot + "/writer", "Write-exclusion", unique[tag])
        require(result.strip(), "Missing editorial answer")
        samples[tag] = result
    texts = {"draft": draft, **{a: samples[b.fill.sha(reqs[a])] for a in ARMS[path]}}
    ids = {a: b.fill.sha(t) for a, t in texts.items()}
    order = list(dict.fromkeys(ids.values()))
    scores = {ids["draft"]: rating}
    for digest in sorted(set(order) - scores.keys(), key=lambda h: b.fill.sha([slot, "grade", h])):
        text = next(t for a, t in texts.items() if ids[a] == digest)
        scores[digest] = validated(client, slot + "/grade", "PersistJudge", b.wires.judge_wire(ref, text),
            lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
    return dict(path=path, unique=len(unique), answers=ids,
                groups={a: order.index(h) for a, h in ids.items()},
                scores={a: scores[h] for a, h in ids.items()})


def main(args):
    trials, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, trials[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k, digest in jobs.items():
            r = json.loads((args.out / NAME / (k + ".json")).read_bytes())
            require(r.pop("input") == digest and r.pop("policy") == FINGERPRINT, "Receipt mismatch")
            r.pop("answers")
            rows[k] = r
        b.fill.save(args.save, dict(version=LOCK, rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
