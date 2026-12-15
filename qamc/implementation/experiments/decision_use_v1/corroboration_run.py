"""Only write and grade personal-link packets that differ from both stored arms."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import personal_run as prior
from paired_jobs import b, local_client, options, wire, validated, run_jobs, FINGERPRINT, encode
from confirmation_results import require
from soft_recovery import retry_writer
from support_results import load
from qamc import corroboration as rule

NAME = "source-corroboration-1"
LOCK = b.fill.sha([prior.LOCK, sha256(Path(rule.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                   sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])


def prepare(args):
    cache = local_client(args.out)
    cases, parent = prior.prepare(args)
    saved = load("personal")["rows"]
    require(set(cases) == set(saved), "Changed reader screen")
    planned = {}
    for key, task, history, ref in prior.u.checks.authority.assignments(args.root.resolve(), args.assets):
        if key.startswith("rp/"):
            client, label, key = prior.full.Scope(cache, cache), key.replace("/", "_"), key[3:]
        else:
            client, label = cache, key.split("/")[-1]
        if label not in cases or not saved[label]["added"]["linked"]:
            continue
        system, view, records, originals, _ = cases[label]
        require(records == history and view["assignment"] == task, "Mismatched data")
        reader = prior.u.checks.LocalReferences(client, key)
        proposals = encode(reader, key, task, records)[1]
        require(sorted({p["id"] for p in proposals}) == originals, "Proposal mismatch")
        review = prior.review(cache, label, view, records, "linked")
        require(len(review) == saved[label]["added"]["linked"], "Invalid review")
        sets = rule.partition(view, proposals, review)
        order = ("repeat", "linked", *rule.MODES)
        if label.startswith("rp_"):
            require(not any(sets.values()), "Changed advice input")
            continue
        first, extended = view, rule.links.project(view, records, review)
        packets = dict(repeat=first, linked=extended)
        for a in rule.MODES:
            packets[a] = rule.project(view, records, proposals, review, a)
        row = json.loads((args.out / prior.NAME / (label+".json")).read_bytes())
        require(row["input"] == parent[label] and row["scores"] == saved[label]["scores"],
                "Changed earlier rating")
        requests, origins, seen = {}, {}, {}
        for arm in order:
            req = wire(system, packets[arm], 8192)
            key_hash = b.fill.sha(req)
            origin = origins[arm] = seen.setdefault(key_hash, arm)
            if arm in ("repeat", "linked"):
                text = retry_writer(cache, prior.NAME + "/" + label + "/writer", "Write-exclusion", req)
                require(b.fill.sha(text) == row["answers"][arm], "Original input not found")
            elif origin == arm:
                requests[arm] = req
        planned[label] = (origins, requests, ref)
    jobs = {k: b.fill.sha([LOCK, k, planned[k]]) for k in sorted(planned, key=lambda s: b.fill.sha([s, NAME]))}
    n = sum(len(v[1]) for v in planned.values())
    require(n == 36 and len(jobs) == 134, "Unexpected intervention count")
    print(LOCK, b.fill.sha({k:v[0] for k,v in planned.items()}), n, flush=True)
    return planned, jobs


def evaluate(client, label, case):
    origins, requests, ref = case
    grades = {}
    for a in sorted(requests, key=lambda name: b.fill.sha([NAME, label, name])):
        text = retry_writer(client, NAME + "/" + label, "Write-exclusion", requests[a])
        grades[a] = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, text),
                              lambda raw: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, raw)))
    return dict(origins=origins, fresh=grades)


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    cases, jobs = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, k: evaluate(c, k, cases[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, expected in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            require(row.pop("policy") == FINGERPRINT and row.pop("input") == expected, "Stale packet")
            rows[key] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
