"""One extra read for personal decisions with previously unassigned records."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os

import unified_run as full
from paired_jobs import ask, b, encode, local_client, options, run_jobs, FINGERPRINT, validated, wire
from confirmation_results import TRACKS, require
from soft_recovery import retry_writer
from qamc import personal_links as rule

u = full.policy
NAME = "personal-links-1"
ARMS = ("repeat", "direct", "linked")
LOCK = b.fill.sha([full.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                              for f in (rule.__file__, __file__)]])


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    cache = local_client(args.out)
    trials, counts, seen = {}, Counter(), Counter()
    for key, task, history, ref in u.checks.authority.assignments(args.root.resolve(), args.assets):
        if key.startswith("rp/"):
            client, label, key, track = full.Scope(cache, cache), key.replace("/", "_"), key[3:], "advice"
        else:
            client, label, track = cache, key.split("/")[-1], ref["track"]
        seen[track] += 1
        prompt, view = u.general(client, key, task, history)
        if not rule.candidate(view, history):
            continue
        reader = u.checks.LocalReferences(client, key)
        proposals = encode(reader, key, task, history)[1]
        if not rule.eligible(view, history, proposals):
            continue
        require(label not in trials, "Duplicate input")
        trials[label] = (prompt, view, history, sorted({p["id"] for p in proposals}), ref)
        counts[track] += 1
    require([seen[t] for t in (*TRACKS, "advice")] == [582, 570, 94, 52] and
            [counts[t] for t in (*TRACKS, "advice")] == [221, 47, 87, 7], "Scope changed")
    jobs = {k: b.fill.sha([LOCK, k, trials[k]]) for k in sorted(trials, key=lambda x: b.fill.sha([NAME, x]))}
    print(LOCK, b.fill.sha(sorted(jobs)), counts, flush=True)
    return trials, jobs


def review(c, key, view, records, arm):
    prompt, data = rule.inquiry(view, records, arm)
    raw = ask(c, NAME + "/" + key + "/read", "Review", wire(prompt, data, 4096))
    try:
        return rule.parse(data, raw)
    except (TypeError, ValueError, KeyError):
        return None


def evaluate(c, key, case, assets):
    prompt, view, records, proposed, ref = case
    slot = NAME + "/" + key
    links = {a: review(c, key, view, records, a)
             for a in sorted(ARMS[1:], key=lambda name: b.fill.sha([slot, name]))}
    opened = {a: len(v or {}) for a, v in links.items()}
    fresh = {a: len(set(v or {}) - set(proposed)) for a, v in links.items()}
    stats = dict(closed=not rule.visible(view), valid={a: v is not None for a, v in links.items()},
                 added=opened, unproposed=fresh, same=(links["direct"] or {}) == (links["linked"] or {}))
    if not any(opened.values()):
        return dict(**stats, scores={}, answers={})
    texts, inputs, scores = {}, {}, {}
    for arm in sorted(ARMS, key=lambda a: b.fill.sha([slot, "write", a])):
        packet = rule.project(view, records, links.get(arm) or {})
        req = wire(prompt, packet, 8192)
        digest = inputs[arm] = b.fill.sha(req)
        if digest not in texts:
            texts[digest] = retry_writer(c, slot + "/writer", "Write-exclusion", req)
    require(stats["same"] == (inputs["direct"] == inputs["linked"]), "Unexpected writer equivalence")

    class Grader:
        def ask(self, part, stage, req):
            return c.ask(NAME + "/" + part, stage, req)

    for digest, answer in texts.items():
        if key.startswith("rp_"):
            grade = full.advice.grade(ref, answer, assets, Grader())
            require(None not in grade.values(), "Unsettled advice grade")
        else:
            grade = validated(c, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                              lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
        scores[digest] = grade
    return dict(**stats, scores={a: scores[h] for a, h in inputs.items()},
                answers={a: b.fill.sha(texts[h]) for a, h in inputs.items()})


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    trials, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, trials[k], args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, digest in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Stale case")
            row.pop("answers")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
