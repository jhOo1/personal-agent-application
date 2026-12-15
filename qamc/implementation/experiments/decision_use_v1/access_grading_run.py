"""Regrade the same drafts, simplified edits and evidence controls across whole tasks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import editor_access_run as batch
import editor_access_results as initial
from confirmation_results import require
from paired_jobs import b, FINGERPRINT, local_client, options, run_jobs
from soft_recovery import retry_writer
from support_results import load
from veto_run import score, JUDGES, WRITER

NAME = "editor-grading-1"
LOCK = b.fill.sha([batch.LOCK, JUDGES, sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])
EDITS = {"personal": ("flat", "existing"), "check": ("generic", "visible")}


def prepare(args):
    require(batch.LOCK == initial.LOCK and b.fill.ACTIVE == WRITER, "Changed writer or study")
    cache = local_client(args.out)
    require(cache.api is None, "Cannot generate replacements during regrading")
    trials, hashes = batch.prepare(args)
    qwen = load("editor_access")
    tracks, _, draft, facts, _, active = initial.select(load("router_audit"))
    initial.validate(qwen, facts, active, draft, tracks)
    records = {}
    ids = {int(key[:3]) for key in trials}
    roster = {f"{i:03d}-{j}" for i in ids for j in range(len(draft[i]))}
    origins = batch.previous.trial.archive.origins()
    general = batch.previous.trial.general
    for key, task, h, ref in general.authority.assignments(args.root, args.assets):
        k = key.split("/")[-1]
        if key.startswith("rp/") or k not in roster:
            continue
        require(k not in records, "Repeated draw")
        i, j = map(int, k.split("-"))
        if k in trials:
            path, requests, original, rating, expected = trials[k]
            require(ref == expected, "Grade reference mismatch")
            row = json.loads((args.out / batch.NAME / (k+".json")).read_bytes())
            require(row.pop("input") == hashes[k] and row.pop("policy") == FINGERPRINT,
                    "Changed editorial job")
            answers = row.pop("answers")
            require(row == qwen["rows"][k] and b.fill.sha(original) == answers["draft"],
                    "Changed grading input")
            texts = {"draft": original}
            for a in EDITS[path]:
                text = retry_writer(cache, batch.NAME+"/"+k+"/writer", "Write-exclusion", requests[a])
                require(b.fill.sha(text) == answers[a], "Different editorial answer")
                texts[a] = text
        else:
            system, view = general.replay_input(cache, key, task, h)
            original, rating = batch.previous.trial.archive.retrieve(
                cache, args.out, k, (system, view, h, None, ref), origins[k])
            texts = {"draft": original}
        require(rating == draft[i][j], "Different initial grade")
        records[k] = ref, texts
    require(records.keys() == roster and len(roster) == 240 and len(ids) == 90, "Missing siblings")
    print(LOCK, b.fill.sha(records), len(records), sum(len(set(v.values())) for _, v in records.values()), flush=True)
    return records


def grade(args, records, judge):
    phase = NAME + "-" + judge
    jobs = {k: b.fill.sha([LOCK, judge, k, records[k]]) for k in
            sorted(records, key=lambda k: b.fill.sha([phase, k]))}

    def run(c, k):
        ref, texts = records[k]
        # The evaluator gets the original benchmark request and one answer.
        # Shuffle distinct texts within a slot. Never pool different draws.
        unique = sorted(set(texts.values()), key=lambda t: b.fill.sha([phase, k, t]))
        values = score(c, phase + "/" + k, ref, dict(enumerate(unique)))
        return dict(judge=judge, scores={name: values[unique.index(s)] for name, s in texts.items()})

    with patch.object(b.fill, "ACTIVE", judge):
        run_jobs(args, phase, jobs, run)
    if not (args.live or args.replay):
        return {}
    results = {}
    for k, digest in jobs.items():
        r = json.loads((args.out / phase / (k+".json")).read_bytes())
        require(r["policy"] == FINGERPRINT and r["input"] == digest and r["judge"] == judge,
                "Different grading receipt")
        results[k] = r["scores"]
    return results


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    b.fill.bridges(args.root.resolve())
    examples = prepare(args)
    results = {judge: grade(args, examples, judge) for judge in JUDGES}
    if args.save and (args.live or args.replay):
        b.fill.save(args.save, dict(version=LOCK, judges=results))
