"""Open the existing decision policy to writing requests with no profile block."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os

import unified_run as full
from panel import partition
from paired_jobs import b, encode, options, run_jobs, FINGERPRINT, validated, wire
from confirmation_results import TRACKS, require
from soft_recovery import retry_writer

u = full.policy
NAME = "commission-extension-1"
ARMS = ("repeat", "blank", "open", "assigned")
LOCK = b.fill.sha([full.LOCK, sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])


def eligible(task, records):
    return bool(records and u.route(task) == "advice" and
                u.correspondence(task["query"]) and not u.uses_specialist(task))


class Reader:
    def __init__(self, client, key):
        self.client, self.key = client, NAME + "/" + key

    def ask(self, slot, stage, request):
        return self.client.ask(self.key + "/" + slot, stage, request)


def packets(client, key, task, records):
    require(eligible(task, records) and u.branch(task, records) == "keep", "Unexpected branch")
    reader = Reader(client, key)
    system, assigned = u.general(reader, key, task, records)
    local = u.checks.LocalReferences(reader, key)
    proposed = encode(local, key, task, records)[3]["open"]
    blank = dict(assigned, decisions=[dict(d, evidence=[]) for d in assigned["decisions"]])
    require(dict(proposed, decisions=[dict(d, evidence=[]) for d in proposed["decisions"]]) == blank,
            "Decision plan changed")
    return system, {"blank": blank, "open": proposed, "assigned": assigned}


def evaluate(client, key, case):
    task, records, ref = case
    prompt, views = packets(client, key, task, records)
    texts, inputs, deliveries = {}, {}, {}
    for arm in sorted(ARMS, key=lambda a: b.fill.sha([NAME, key, a])):
        if arm == "repeat":
            deliveries[arm] = full.advice.control(client, NAME + "/" + key, task, records)[0]
            continue
        req = wire(prompt, views[arm], 8192)
        digest = inputs[arm] = b.fill.sha(req)
        if digest not in texts:
            texts[digest] = retry_writer(client, NAME + "/" + key + "/writer", "Write-exclusion", req)
        deliveries[arm] = texts[digest]
    scores = {}
    for a, answer in deliveries.items():
        scores[a] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, answer),
                              lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
    return dict(scores=scores, answers={a: b.fill.sha(t) for a, t in deliveries.items()},
                edges={a: sum(len(d["evidence"]) for d in v["decisions"]) for a, v in views.items()},
                same={a: inputs[a] == inputs["assigned"] for a in ("open", "blank")})


def prepare(root):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(root.resolve() / "token-cache")
    cards = partition(root.resolve())[0]
    trials, counts = {}, Counter()
    for i, c in sorted(cards.items()):
        if not eligible(c["task"], c["sources"]):
            continue
        counts[c["track"]] += 1
        for k in u.checks.authority.selected.prior.draws(c):
            trials[f"{i:03d}-{k}"] = (c["task"], c["sources"], c)
    require([counts[t] for t in TRACKS] == [6, 5, 6] and len(trials) == 39, "Scope changed")
    jobs = {k: b.fill.sha([LOCK, k, trials[k]]) for k in sorted(trials, key=lambda s: b.fill.sha([NAME, s]))}
    print(LOCK, b.fill.sha(sorted(jobs)), counts, flush=True)
    return trials, jobs


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    trials, jobs = prepare(args.root)
    run_jobs(args, NAME, jobs, lambda client, key: evaluate(client, key, trials[key]))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, digest in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Stale case")
            row.pop("answers")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
