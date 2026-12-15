"""Hold the draft and the generic editor fixed across three ways to request review."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import editor_access_run as old
from confirmation_results import require
from paired_jobs import FINGERPRINT, ask, b, local_client, options, run_jobs, validated, wire
from soft_recovery import retry_writer
from support_results import load

NAME = "review-budget-1"
trial = old.previous.trial
LOCK = b.fill.sha([old.LOCK, sha256(Path(__file__).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest()])


def recover(client, out, key, case, rating, ref, req, published):
    reqs = old.previous.inputs(client, key, case, "check")
    name, base, exposed = old.inputs(client, key, case, "check")
    require(name == "generic" and base == reqs[name] == req, "Different generic request")
    reqs["visible"] = exposed
    fingerprint = b.fill.sha([old.LOCK, key, ("check", reqs, case[2], rating, ref)])
    row = json.loads((out / old.NAME / (key + ".json")).read_bytes())
    require(row.pop("input") == fingerprint and row.pop("policy") == FINGERPRINT,
            "Wrong earlier intervention")
    ids = row.pop("answers")
    answer = retry_writer(client, old.NAME + "/" + key + "/writer", "Write-exclusion", req)
    require(row == published and ids[name] == b.fill.sha(answer) and
            ids["draft"] == b.fill.sha(case[2]), "Wrong answer or score")
    return ids[name], row["scores"][name]


def prepare(args):
    roster, _, earlier = trial.drafts(args)
    client = local_client(args.out)
    archive = load("editor_access")
    require(archive["version"] == old.LOCK and b.fill.ACTIVE == "qwen3.8-flash-next",
            "Different editor")
    data, approved, focused = {}, set(), set()
    for k, (path, case, score, ref) in roster.items():
        if path != "check":
            continue
        slot = trial.checks.NAME + "-" + case[4]["test"] + "/" + k
        for private, key, chosen in [(True, "private", approved), (False, "public", focused)]:
            flag = trial.verified_read(client, slot, case, private)
            require(flag is earlier[k]["flags"][key], "Reviewer decision drift")
            if flag is True:
                chosen.add(k)
        sys, body = trial.rule.edit(*case, authorized=True, focused=False)
        assignment = case[0]["assignment"]
        require(body == dict(assignment=assignment, draft=case[2], focus=assignment["query"],
                             check=trial.claim.basis.GENERAL), "Uncontrolled access")
        edit = wire(sys, body, 8192)
        review = wire(trial.claim.REVIEW, body, 4096)
        reuse = (recover(client, args.out, k, case, score, ref, edit, archive["rows"][k])
                 if k in approved else None)
        data[k] = (review, edit, case[2], score, ref, reuse)
    require((len(data), len(approved), len(focused)) == (283, 133, 220) and
            approved == {k for k, row in archive["rows"].items() if row["path"] == "check"},
            "Wrong draft pool")
    jobs = {k: b.fill.sha([LOCK, k, data[k]])
            for k in sorted(data, key=lambda k: b.fill.sha([NAME, k]))}
    print(LOCK, b.fill.sha(jobs), "reviews", len(jobs), "edit reuse", len(approved), flush=True)
    return data, jobs


def evaluate(client, k, datum):
    review, edit, draft, score, ref, reuse = datum
    slot = NAME + "/" + k
    raw = ask(client, slot + "/review", "Review", review)
    try:
        flag = trial.claim.locate(draft, raw)
    except (ValueError, TypeError):
        flag = None
    if reuse:
        digest, score = reuse
    else:
        answer = retry_writer(client, slot + "/writer", "Write-exclusion", edit)
        require(answer.strip(), "Empty edit")
        digest = b.fill.sha(answer)
        if answer != draft:
            score = validated(client, slot + "/score", "PersistJudge", b.wires.judge_wire(ref, answer),
                              lambda r: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, r)))
    return dict(task=flag, reuse=bool(reuse), score=score, changed=digest != b.fill.sha(draft),
                answer=digest)


def main(args):
    data, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, data[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k, digest in jobs.items():
            row = json.loads((args.out / NAME / (k + ".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Wrong receipt")
            row.pop("answer")
            rows[k] = row
        b.fill.save(args.save, dict(version=LOCK, inputs=b.fill.sha(jobs), rows=rows))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
