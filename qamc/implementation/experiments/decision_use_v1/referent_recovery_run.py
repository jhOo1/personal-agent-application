"""Record a separate format-recovery intervention on the same reader receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from paired_jobs import b, options, FINGERPRINT, local_client, run_jobs, wire, ask
import referent_run as strict
from confirmation_results import require
from support_results import load

NAME = "restore-referent-format-v1"
LOCK = b.fill.sha([strict.LOCK, sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])


def recover(task, proposed, text):
    """Add the outer JSON array only. The original validator checks every pair."""
    body = text.strip()
    if body.startswith("```") and body.endswith("```"):
        body = body.split("\n", 1)[-1].rstrip("`").strip()
    if not body.startswith("[") or not body.endswith("]"):
        raise ValueError("Missing pair")
    return strict.policy.parse(task, proposed, "[" + body + "]")


def reread(client, task, options):
    reads = strict.review(client, task, options)
    for arm, flag in reads.items():
        if flag is not None:
            continue
        req = wire(*strict.policy.inquiry(task, options, arm), 4096)
        for i in range(3):
            raw = ask(client, strict.NAME + "/" + arm + "/" + str(i), "Referent", req)
            try:
                reads[arm] = recover(task, options, raw)
            except (KeyError, TypeError, ValueError):
                continue
            break
    return reads


def prepare(args):
    jobs, cases = strict.prepare(args)
    old = load("referent")
    require(old["version"] == strict.LOCK and set(cases) == set(old["rows"]), "Cohort drift")
    client = local_client(args.out)
    masks, changed = {}, {}
    for label, (_, view, scoped, _) in cases.items():
        items = strict.policy.candidates(scoped, False)
        key = b.fill.sha([view["assignment"], items])
        if key not in masks:
            masks[key] = reread(client, view["assignment"], items)
        prior = old["rows"][label]["choices"]
        for arm, choices in masks[key].items():
            require(prior[arm] is None or choices == prior[arm], "Replaced a valid read")
        if prior != masks[key]:
            changed[label] = b.fill.sha([LOCK, jobs[label], masks[key]])
    require(len(changed) == 87, "Different recovery count")
    print(LOCK, len(changed), "format changes", flush=True)
    return changed, cases, masks


def main(args):
    jobs, cases, masks = prepare(args)

    def fixed(client, task, items):
        # No live client sees the readers. Only the frozen writer and grader can be called.
        return masks[b.fill.sha([task, items])]

    with patch.object(strict, "review", fixed):
        run_jobs(args, NAME, jobs, lambda c, l: strict.evaluate(c, l, cases[l], args.assets))
    if args.live or args.replay:
        data = {}
        for label, digest in jobs.items():
            r = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(r["input"] == digest and r["policy"] == FINGERPRINT, "Stale record")
            ids = {}
            for item in r["records"].values():
                h = item["writer"]
                require(ids.setdefault(h, item) == item, "Resampled writer")
            data[label] = dict(n=r["n"], choices=r["choices"], groups={
                a: list(ids).index(m["writer"]) for a, m in r["records"].items()},
                scores={a: m["score"] for a, m in r["records"].items()})
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, changes=data))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
