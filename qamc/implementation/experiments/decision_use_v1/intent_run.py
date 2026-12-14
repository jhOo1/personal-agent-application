"""Prospective trial of the frozen ranking rule on new RPEval source-pool questions."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import os
import json

import exception_run as previous
import intent_sample as sampler
from paired_jobs import b, options, run_jobs, wire, FINGERPRINT
from routing_check import inputs, rpe
from confirmation_results import require
from qamc import preference_priority as policy
from soft_recovery import retry_writer
import runtime_core as core

NAME = sampler.NAME
DIGEST = "a8c577ef1bf0792590bb5ad920a6f5ec546f82bca1d8449c60107ab57a997f13"
LOCK = b.fill.sha([previous.LOCK, DIGEST, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (policy.__file__, sampler.__file__, sampler.roster.__file__, __file__)]])
ARMS = ("v41", "strict", "first", "flat", "plan")


class Trial:
    def __init__(self, client, key):
        self.journal = client
        self.prefix = NAME + "/" + key + "/"
        self.intent = None

    def ask(self, slot, stage, request):
        raw = self.journal.ask(self.prefix + slot, stage, request)
        if stage == "IPE":
            self.intent = raw
        return raw


def generate(client, key, task, records):
    base, meta = previous.prior.advice.control(client, key, task, records)
    action = meta["action"]
    require(action in policy.source_exception.EMPTY | {"SPECIALIST_COMPACT", "NATIVE_OPEN", "KEEP"},
            "Unknown route")
    order = None
    if client.intent:
        parsed = core.rankings(core.public(task, records), core.parse_object(client.intent))
        order = parsed[records[0]["memory_id"]]

    def read():
        return previous.prior.support.compile_policy(client, key, task, records)[1]

    packet = policy.replacement(action, order, records, read, mode="first")
    groups = dict.fromkeys(ARMS, "base")
    drafts = {"base":base}
    if packet is not None:
        strict = policy.replacement(action, order, records, lambda:packet)
        prompt, view = previous.prior.support.action.writer(packet, "use")
        outline = policy.source_exception.retain(view, set())
        arms = dict(first=view, plan=outline, flat=dict(outline, records=records))
        for a in sorted(arms, key=lambda a: b.fill.sha([key,a])):
            req = wire(prompt, arms[a], 8192)
            h = groups[a] = b.fill.sha(req)
            if h not in drafts:
                drafts[h] = retry_writer(client, "rewrite", "Write-exclusion", req)
        if strict is not None:
            require(strict == packet, "Different evidence")
            groups["strict"] = groups["first"]
    return drafts, groups, order, action


def assignment(q, text):
    return inputs(rpe.rpeval_public(dict(question=q, persona=text), ""))


def reference(q, text, role):
    return dict(question=q, persona=text, intent_type=role, reason="未提供")


def evaluate(journal, key, case, assets):
    _, role, q, text = case
    client = Trial(journal, key)
    drafts, groups, order, action = generate(client, key, *assignment(q, text))
    ref = reference(q, text, role)
    scores = {k:previous.prior.advice.grade(ref, ans, assets, client) for k,ans in drafts.items()}
    require(all(None not in m.values() for m in scores.values()), "Incomplete grade")
    return dict(action=action, order=order, groups={a:list(drafts).index(groups[a]) for a in ARMS},
                answers={a:b.fill.sha(drafts[groups[a]]) for a in ARMS},
                scores={a:scores[groups[a]] for a in ARMS})


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    data, _ = sampler.sample(args.assets / "rp.zip")
    require(sampler.rank(data) == DIGEST, "Roster drift")
    jobs = {l:b.fill.sha([LOCK, l, r]) for l,r in data.items()}
    for key, (_,role,q,text) in data.items():
        task, records = assignment(q, text)
        require(task == dict(query=q, current_context="", facts=[]) and
                records == [dict(memory_id="M0", text=text)], "Unexpected model-visible fields")
    for role in sampler.roster.TYPES:
        rpe.single_wire(reference("a","b",role), "dry", args.assets / "rp.zip")
    print(LOCK, DIGEST, len(data), flush=True)
    run_jobs(args, NAME, jobs, lambda c,l:evaluate(c, l, data[l], args.assets))
    if args.live or args.replay:
        rows = []
        for label,(qid,role,_,_) in data.items():
            r = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(r["policy"] == FINGERPRINT and r["input"] == jobs[label], "Mismatched input")
            rows.append(dict(label=label, question=qid, role=role,
                             **{k:r[k] for k in ("action","order","groups","scores")}))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, digest=DIGEST, rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
