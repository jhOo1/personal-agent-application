"""Complete the paired development panel without touching prior answers or scores."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import os

import advice_retest
import exception_run as previous
from paired_jobs import FINGERPRINT, b, options, run_jobs
from confirmation_results import require
from support_results import load

NAME = "bounded-history-panel-v1"
LOCK = b.fill.sha([advice_retest.LOCK, previous.LOCK,
                   sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])


class Fresh:
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, request):
        return self.client.ask(NAME + "/" + slot, stage, request)


def sample(assets, out):
    advice = previous.prior.advice
    all_cases = {l: (t, s, row) for l,t,s,row in previous.prior.sample.advice_cases(assets / "rp.zip")}
    seen = {}
    groups = (
        ("advice_retest", advice_retest, advice.cases(assets)),
        ("frontier", previous.prior, previous.prior.sample.assignments(assets)),
        ("exception", previous, previous.cases(assets)),
    )
    for name, module, roster in groups:
        ledger = load(name)
        require(module.LOCK == ledger["version"], "Inherited procedure changed")
        rows = {r["label"]: r for r in ledger["rows"]}
        require(set(rows) == set(roster), "Unmatched batch")
        for label, case in roster.items():
            require(label not in seen and case[-3:] == all_cases[label], "Changed public input")
            r = json.loads((out / module.NAME / (label + ".json")).read_bytes())
            key = [module.LOCK,*case] if module is advice_retest else [module.LOCK,label,case]
            require(r["policy"] == FINGERPRINT and r["input"] == b.fill.sha(key) and
                    rows[label]["scores"] == r["scores"], "Stale grade")
            seen[label] = name
    qids = sorted({t["query"] for t,_,_ in all_cases.values()})
    remaining = {l: all_cases[l] for l in sorted(set(all_cases)-set(seen), key=lambda x: b.fill.sha([NAME,x]))}
    require(len(qids) == 185 and len(seen) == 482 and len(remaining) == 118 and
            sum(len(s) == 1 for _,s,_ in remaining.values()) == 10, "Changed panel")
    mapping = {l: [seen.get(l, "completion"), qids.index(t["query"]), len(s)] for l,(t,s,_) in all_cases.items()}
    return remaining, mapping


def generate(client, label, case, assets):
    task, history, ref = case
    c = Fresh(client)
    answer, meta = previous.prior.advice.control(c, label, task, history)
    action = meta["action"]
    require(action in previous.policy.EMPTY | {"SPECIALIST_COMPACT","NATIVE_OPEN","KEEP"}, "Unknown route")
    replacement = None
    denied = previous.policy.denied(action)
    if denied and len(history) == 1:
        _, packet, _ = previous.prior.support.compile_policy(c, label, task, history)
        candidate = previous.policy.alternatives(action, packet, history).get("one_record")
        if candidate is not None:
            req = previous.wire(*previous.prior.support.action.writer(candidate, "use"), 8192)
            replacement = previous.retry_writer(c, label + "/write", "Write-exclusion", req)
    scores = dict(v41=previous.prior.advice.grade(ref, answer, assets, c))
    scores["one_record"] = (scores["v41"] if replacement is None else
                            previous.prior.advice.grade(ref, replacement, assets, c))
    require(all(None not in s.values() for s in scores.values()), "Incomplete grade")
    return dict(scores=scores, changed=replacement is not None, denied=denied,
                answers=[b.fill.sha(x) for x in (answer, replacement) if x is not None])


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    cases, mapping = sample(args.assets, args.out)
    jobs = {l: b.fill.sha([LOCK,l,c]) for l,c in cases.items()}
    print(LOCK, b.fill.sha(mapping), len(jobs), flush=True)
    run_jobs(args, NAME, jobs, lambda c, l: generate(c, l, cases[l], args.assets))
    if args.save and (args.live or args.replay):
        new = {}
        for label, digest in jobs.items():
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row["input"] == digest and row["policy"] == FINGERPRINT, "Changed output")
            new[label] = {k:row[k] for k in ("denied","changed","scores")}
        b.fill.save(args.save, dict(version=LOCK, roster=mapping, new=new))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
