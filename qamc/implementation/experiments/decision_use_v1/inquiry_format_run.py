"""Recover exactly equivalent JSON encodings of unanswered lookups. No new planner calls."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json

import inquiry_run as first
from qamc import question_format as fmt
from paired_jobs import b, FINGERPRINT, local_client, options, run_jobs
from confirmation_results import require
import inquiry_results as strict

NAME = "inquiry-format-1"
LOCK = b.fill.sha([first.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (fmt.__file__, __file__)]])
FORMATS = SimpleNamespace(questions=fmt.questions, answers=fmt.answers, links=first.rule.links,
                         inquiry=first.rule.inquiry, lookup=first.rule.lookup, project=first.rule.project)


class Pinned:
    """Never request a new plan or replace a strict receipt."""
    def __init__(self, cache, live, prefix, pending):
        self.cache, self.live = cache, live
        self.prefix, self.pending = prefix, pending

    def ask(self, slot, stage, req):
        if stage == "Review":
            if slot != self.prefix + "/read":
                raise ValueError("Changed read address")
            if req["messages"][0]["content"] == fmt.rule.ASK or not self.pending:
                return self.cache.ask(slot, stage, req)
        return self.live.ask(slot, stage, req)


def main(args):
    data = json.loads((args.out.parent/"inquiry.json").read_bytes())
    strict.accounting(data)
    cache = local_client(args.out)
    cases, previous = first.prior.prepare(args)
    eligible = {}
    for k,r in data["rows"].items():
        if r["questions"] is not None and (not r["questions"] or all(r["valid"].values())):
            continue
        saved = json.loads((args.out / first.NAME / (k+".json")).read_bytes())
        require(saved.pop("input") == b.fill.sha([first.LOCK,previous[k]])
                and saved.pop("policy") == FINGERPRINT, "Stale question receipt")
        saved.pop("answers")
        require(r==saved,"Different question scores")
        eligible[k] = b.fill.sha([LOCK,k,previous[k],r])
    jobs = {k:eligible[k] for k in sorted(eligible, key=lambda k:b.fill.sha([k,NAME]))}
    print(LOCK, b.fill.sha(sorted(jobs)), len(jobs), flush=True)

    def run(c, k):
        slot = first.NAME + "/" + k
        client = Pinned(cache,c,slot,data["rows"][k]["questions"] is None)
        return first.evaluate(client,k,cases[k],args.assets)

    with patch.object(first,"rule",FORMATS):
        run_jobs(args,NAME,jobs,run)
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out / NAME / (k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Incomplete recovery")
            r.pop("answers")
            rows[k]=r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
