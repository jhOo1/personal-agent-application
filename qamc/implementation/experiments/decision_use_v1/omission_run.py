"""One label-free screen on each previously paired optional-first presentation."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import intent_run as trial
from confirmation_results import require
from intent_results import prepare as verified, LOCK as PARENT
from paired_jobs import b, ask, options, run_jobs, wire, FINGERPRINT
from support_results import load
import omission_probe as probe

NAME = "omission-probe-1"
LOCK = b.fill.sha([PARENT, FINGERPRINT, *[sha256(Path(f).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest() for f in (__file__, probe.__file__)]])


def prepare(args):
    data, _ = trial.sampler.sample(args.assets / "rp.zip")
    require(trial.sampler.rank(data) == trial.DIGEST and trial.LOCK == PARENT and
            b.fill.ACTIVE == "qwen3.8-flash-next", "Roster or model changed")
    trials = {}
    for r in verified(load("intent"), load("intent_meta")):
        if trial.policy.should_read(r["action"], r["order"], 1, "first"):
            k = r["label"]
            group, role, query, text = data[k]
            require((group, role) == (r["question"], r["role"]), "Unmatched profile")
            payload = dict(request=query, record=text)
            req = wire(probe.PROMPT, payload, 4096)
            require(json.loads(req["messages"][1]["content"]) == payload, "Unexpected fields")
            trials[k] = req
    require(len(trials) == 108, "Missing opportunities")
    jobs = {k: b.fill.sha([LOCK, k, trials[k]]) for k in sorted(trials, key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK, b.fill.sha(jobs), len(trials), flush=True)
    return trials, jobs


def evaluate(client, k, req):
    raw = ask(client, NAME + "/" + k, "Review", req)
    try:
        flag = probe.check(raw, **json.loads(req["messages"][1]["content"]))
    except (ValueError, TypeError):
        flag = None
    return dict(flag=flag)


def main(args):
    data, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k:evaluate(c, k, data[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k, digest in jobs.items():
            row = json.loads((args.out / NAME / (k + ".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT and
                    set(row) == {"flag"}, "Wrong receipt")
            rows[k] = row["flag"]
        b.fill.save(args.save, dict(version=LOCK, inputs=b.fill.sha(jobs), rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
