"""Matched per-edge readers on all routed personal advice and persistence packets."""
import argparse
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path

import support_confirm as selected
import support as candidate
from background import cohort
from support_results import POLICY, PROTOCOL
from confirmation_results import TRACKS, require
from paired_jobs import run_jobs, options, wire, ask, validated, b, local_client, FINGERPRINT
from advice import grade
from qamc import decision_authority as rule

NAME = "authority-v1"
LOCK = b.fill.sha([PROTOCOL, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (rule.__file__, __file__)]])
READERS = tuple(rule.READERS)


def assignments(root, assets):
    yield from cohort(root, assets)
    cards, dev, reserve = selected.prior.partition(root)
    for i in sorted(set(cards) - set(dev + reserve)):
        card = cards[i]
        if selected.prior.eligible(card["task"], card["sources"]):
            for k in selected.prior.draws(card):
                yield f"{selected.NAME}/{i:03d}-{k}", card["task"], card["sources"], card


def prepare(args):
    require(selected.VERSION == PROTOCOL and candidate.LOCK == POLICY, "Candidate drift")
    client = local_client(args.out)
    jobs, tasks = {}, {}
    seen, affected = Counter(), Counter()
    for key, t, sources, ref in assignments(args.root.resolve(), args.assets):
        advice = key.startswith("rp/")
        track = "advice" if advice else ref["track"]
        seen[track] += 1
        _, packet, _ = candidate.compile_policy(client, key, t, sources)
        instruction, view = candidate.action.writer(packet, "use")
        links = rule.shortlist(view, sources)
        if not links:
            continue
        label = key.replace("/", "_") if advice else key.split("/")[-1]
        require(label not in tasks, "Id collision")
        tasks[label] = instruction, view, links, ref
        jobs[label] = b.fill.sha([LOCK, label, tasks[label]])
        affected[track] += 1
    axes = (*TRACKS, "advice")
    require(seen == dict(zip(axes, (582, 570, 94, 52))), "Unexpected routing")
    require(affected == dict(zip(axes, (48, 33, 72, 23))), "Unexpected candidates")
    print(LOCK, "eligible", dict(affected), flush=True)
    return jobs, tasks


def review(client, label, view, links, *, prefix=NAME):
    result = {}
    for arm in READERS[::1 if int(b.fill.sha(label)[0], 16) % 2 else -1]:
        request = wire(*rule.inquiry(view, links, arm), 4096)
        result[arm] = validated(client, f"{prefix}/{label}/{arm}", "CheckAuthority", request,
                                partial(rule.parse, view))
    return result


def paired(client, label, case, assets):
    instruction, view, links, ref = case
    masks = review(client, label, view, links)
    masks["repeat"] = [True] * len(links)
    records = {}
    # All arms inherit the previous score if neither changes a byte. Otherwise
    # regenerate the control too, sharing only identical requests within a draw.
    if not all(all(x) for x in masks.values()):
        unique = {}
        for arm in sorted(masks, key=lambda x: b.fill.sha([x, label])):
            req = wire(instruction, rule.project(view, masks[arm]), 8192)
            digest = b.fill.sha(req)
            if digest not in unique:
                ans = ask(client, f"{NAME}/{label}/writer", "Write-exclusion", req)
                if label.startswith("rp_"):
                    score = grade(ref, ans, assets, client)
                    require(None not in score.values(), "Missing advice grade")
                else:
                    score = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, ans),
                                      lambda x: b.settle.checked_score(ref["track"], b.wires.parse_rating(ref, x)))
                unique[digest] = dict(writer=digest, answer=b.fill.sha(ans), score=score)
            records[arm] = unique[digest]
    return dict(kinds=[x["kind"] for x in links], masks=masks, records=records)


def main(args):
    jobs, tasks = prepare(args)
    run_jobs(args, NAME, jobs, lambda c, label: paired(c, label, tasks[label], args.assets))
    if args.live or args.replay:
        rows = []
        for label, digest in sorted(jobs.items()):
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row["input"] == digest and row["policy"] == FINGERPRINT, "Stale input")
            rows.append(dict(label=label, kinds=row["kinds"], masks=row["masks"],
                             scores={a: x["score"] for a, x in row["records"].items()}))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, rows=rows))
        print("Fresh draws per arm", sum(bool(r["scores"]) for r in rows))


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
