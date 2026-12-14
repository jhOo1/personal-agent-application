"""Fill only the missing scope checks in the second 52-request advice panel."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os

import unified as policy
import advice
import advice_retest as parent
from confirmation_results import require
from paired_jobs import ask, b, FINGERPRINT, local_client, options, run_jobs, wire
from soft_recovery import retry_writer
from support_results import load

NAME = "unified-general-second"
LOCK = b.fill.sha([policy.checks.LOCK, parent.LOCK, *[
    sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (__file__,policy.__file__,policy.letters.__file__,policy.letters.lp.__file__,
              policy.preference_priority.__file__,policy.letter_perspective.__file__)]])


def prepare(args, cache):
    cases = advice.cases(args.assets)
    prior = load("advice_retest")
    require(prior["version"] == parent.LOCK, "Different first-stage workflow")
    expected = {r["label"]:r for r in prior["rows"]}
    require(set(expected)==set(cases) and len(cases)==52, "General roster changed")
    parents = {}
    original = parent.Fresh(cache)
    for label, (task, history, ref) in cases.items():
        src = json.loads((args.out/parent.NAME/(label+".json")).read_bytes())
        require(src["policy"] == FINGERPRINT and src["input"] == b.fill.sha([parent.LOCK, task, history, ref])
                and src["scores"] == expected[label]["scores"], "Parent result drift")
        require(policy.branch(task, history) == "compile", "Unplanned route")
        _, packet, _ = parent.support.compile_policy(original, label, task, history)
        prompt, view = parent.support.action.writer(packet, "use")
        empty = dict(view, decisions=[dict(d,evidence=[]) for d in view["decisions"]])
        for name, payload in (("empty",empty),("support",view)):
            req = wire(prompt,payload,8192)
            require(b.fill.sha(req)==src["requests"][name], "Unmatched writer input")
            answer = ask(original, label + "/writer", "Write-exclusion", req)
            require(b.fill.sha(answer)==src["answers"][name], "Unmatched answer")
        parents[label] = src
    return cases, parents


class Scope:
    """All prior reader calls are immutable. Allow only two new reader stages."""
    def __init__(self, cache, client):
        self.prior = parent.Fresh(cache)
        self.client = client

    def ask(self, slot, stage, req):
        if stage in ("Mandate","Referent"):
            return self.client.ask(NAME + "/" + slot,stage,req)
        return self.prior.ask(slot,stage,req)


def evaluate(cache,client,key,case,src,assets):
    task, history, ref = case
    req = policy.request(Scope(cache, client), key, task, history, policy.Incumbent())
    digest = b.fill.sha(req)
    for arm in ("support","empty"):
        if digest == src["requests"][arm]:
            return dict(origin=arm, request=digest, answer=src["answers"][arm], scores=src["scores"][arm])
    answer = retry_writer(client,NAME + "/" + key + "/writer","Write-exclusion",req)
    scores = advice.grade(ref,answer,assets,client)
    require(None not in scores.values(),"Missing grade")
    return dict(origin="new", request=digest, answer=b.fill.sha(answer), scores=scores)


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    cache = local_client(args.out)
    cases, parents = prepare(args,cache)
    jobs = {k:b.fill.sha([LOCK,k,cases[k],parents[k]]) for k in sorted(cases)}
    print(LOCK,b.fill.sha(jobs),len(jobs),flush=True)
    run_jobs(args, NAME, jobs, lambda c,k:evaluate(cache,c,k,cases[k],parents[k],args.assets))
    if not args.live and not args.replay:
        return
    rows = {}
    for k,value in jobs.items():
        r = json.loads((args.out/NAME/(k+".json")).read_bytes())
        require(r["input"] == value and r["policy"] == FINGERPRINT, "Stale decision")
        rows[k] = dict(origin=r["origin"],scores=r["scores"])
    print(Counter(r["origin"] for r in rows.values()))
    if args.save:
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
