"""A task-only check on a proposed style edit. The two drafts are frozen."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import letter_necessity as parent
from letter_necessity_results import validate, VERSION, ROSTERS
from paired_jobs import ask, b, options, FINGERPRINT, run_jobs, wire
import recipient_choice as choice
from confirmation_results import require
from support_results import load

NAME = "recipient-choice-1"
LOCK = b.fill.sha([parent.LOCK] + [sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                  for path in (__file__, choice.__file__)])
panel = parent.panel


def prepare(args):
    """Recover both drafts and their original judgments locally before calling a verifier."""
    args.stage = "pilot"
    full = panel.lp.benchmark(args.root)
    index, digests = parent.prepare(args, full)
    require(parent.LOCK == VERSION and b.fill.sha(digests) == ROSTERS["pilot"], "Changed pilot")
    local = panel.local_client(args.out)
    require(local.api is None, "No network during replay")
    previous = load("necessity_pilot")
    grades = {r["i"]: r["results"] for r in validate(previous)}
    cases = {}
    for label, (row, wires, *_) in panel.lp.panel(full, args.root).items():
        _, specs, tag, source = index[label]
        record = previous["rows"][label]
        prior = panel.joint.joint_request(full, row, wires["brief"])
        require(b.fill.sha(prior) == source == record["original_input"] and tag == record["tag"],
                "Wrong letter")
        data = json.loads(prior["messages"][1]["content"])
        require(data == json.loads(specs["short"]["messages"][1]["content"]), "Different draft")
        texts = {"incumbent": panel.joint.editor(local, label, prior),
                 "short": panel.joint.editor(local, parent.NAME+"/"+label+"/short", specs["short"])}
        answers = {k:b.fill.sha(v) for k,v in texts.items()}
        prior_log = json.loads((args.out / panel.joint.NAME / (label+".json")).read_bytes())
        require(answers["incumbent"] == prior_log["answer"] and
                answers["short"] == record["scores"]["short"]["answer"], "Replaced text")
        for arm, text in texts.items():
            fields, result = panel.lp.judge(full, row, text, local)
            summary = panel.joint.summary(text, fields, result, row["preference_attribute"])
            old = grades[tag["i"]][arm]
            require(len(fields) == 6 and panel.encode(result) == old["outcome"]
                    and summary["brevity"] == old["brief"] and summary["emphasis"] == old["emphasis"]
                    and summary.get("tone") == old["tone"], "Unmatched rating")
        calls = {k:wire(choice.PROMPT, body, 4096) for k,body in choice.inputs(data, texts)}
        cases[label] = (dict(tag=tag, answers=answers, original_input=source), calls)
    require(set(cases) == set(index), "Missing pair")
    jobs = {k:b.fill.sha([LOCK, k, cases[k][0], list(cases[k][1].items())])
            for k in sorted(cases, key=lambda key:b.fill.sha([NAME, key]))}
    print(LOCK, b.fill.sha(jobs), len(jobs), "paired letters", flush=True)
    return cases, jobs


def evaluate(client, label, case):
    tags, calls = case
    votes = {k:[None,None] for k in choice.CONDITIONS}
    for k, index in sorted(calls, key=lambda x:b.fill.sha([NAME,label,x])):
        key = f"{NAME}/{label}/{k}/{index}"
        raw = ask(client, key, "Review", calls[k,index])
        try:
            votes[k][index] = choice.vote(raw)
        except ValueError:
            votes[k][index] = "invalid"
    return dict(tags, votes=votes, selected={k:choice.resolve(v) for k,v in votes.items()})


def main(args):
    cases, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c,k:evaluate(c, k, cases[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, token in jobs.items():
            row = json.loads((args.out / NAME / (key+".json")).read_bytes())
            require(row.pop("input") == token and row.pop("policy") == FINGERPRINT, "Changed policy")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, roster=b.fill.sha(jobs), rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
