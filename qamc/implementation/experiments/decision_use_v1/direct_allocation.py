"""Complete the optional-first pool under exactly the same one-call writer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from collections import Counter
import selected_direct as s
from confirmation_results import require

NAME = "direct-allocation-v1"


def roster(args):
    tr = s.trial
    pool, _ = tr.sampler.sample(args.assets/"rp.zip")
    require(tr.sampler.rank(pool) == tr.DIGEST, "Changed balanced draw")
    base = s.panels()["balanced"]
    prior = s.load("selected_direct")
    require(s.fill.sha(prior) == s.load("selected_direct_stats")["ledger"], "Different prior run")
    groups = {}
    for r in s.load("intent")["rows"]:
        k = r["label"]
        if not tr.policy.should_read(r["action"], r["order"], 1, "first"):
            continue
        q, role, text, pref = pool[k]
        require(q == r["question"] and role == r["role"], "Stratum mismatch")
        task, history = tr.assignment(text, pref)
        request = s.profile_pairs.direct_requests(task, history)["direct_decisive"]
        if base[k]["eligible"]:
            require(r["order"] == "BCA" and prior["rows"][k]["request"] == s.fill.sha(request),
                    "Writer changed")
            continue
        require(r["order"] == "BAC" and r["scores"]["strict"] == r["scores"]["v41"], "Wrong arm")
        groups[k] = (request, tr.reference(text, pref, role), s.prior_hash(args.out, k, base[k]),
                     base[k]["anchor"])
    require(len(groups) == 88 and not groups.keys() & prior["rows"].keys(), "Wrong sample")
    return groups


def main(args):
    jobs = roster(args)
    require(s.fill.ACTIVE == "qwen3.8-flash-next", "Writer changed")
    policy = s.fill.sha([s.fill.ACTIVE, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                    for f in (__file__, s.__file__, s.advice.__file__, s.profile_pairs.__file__)]])
    stamps = {k:s.fill.sha([policy,k,jobs[k]]) for k in sorted(jobs)}
    print(policy, s.fill.sha(stamps), len(stamps), flush=True)
    s.run_jobs(args, NAME, stamps, lambda c,k:s.execute(c,k,jobs[k],args.assets))
    if args.replay and args.save:
        rows = {}
        for key, stamp in stamps.items():
            reply = json.loads((args.out/NAME/(key+".json")).read_bytes())
            require(reply.pop("policy")==s.FINGERPRINT and reply.pop("input")==stamp, "Receipt drift")
            rows[key] = reply
        s.fill.save(args.save, dict(policy=policy, roster=s.fill.sha(stamps), rows=rows))


if __name__ == "__main__":
    parser = s.options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
