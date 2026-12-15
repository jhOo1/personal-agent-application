"""Edit only anchored spans when the author requests an objective perspective."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import perspective_run as first
from confirmation_results import require
from paired_jobs import b, FINGERPRINT, options, run_jobs
from support_results import load
from qamc import voice_edits as rule


NAME = "voice-patches-1"
LOCK = b.fill.sha([first.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (rule.__file__, __file__)]])
STAGES = {"pilot": 16, "extension": 62, "rounds": 156}


def allowed(stage):
    if stage == "pilot":
        return
    from voice_results import report
    report_name = "voice_pilot" if stage == "extension" else "voice_extension"
    require(report(load(report_name))["advance"], "Panel did not qualify")


def prepare(args):
    allowed(args.panel)
    root = args.root.resolve()
    full = first.panel.lp.benchmark(root)
    rows, roster = full.dataset(root)
    originals = load("perspective_history")
    pilot = set(load("perspective_pilot")["rows"])
    cases = {}
    for i, (row, meta) in enumerate(zip(rows, roster, strict=True)):
        _, task, records, _ = full.public(row["prompt"])
        if not rule.directions(records):
            continue
        for draw in range(1, 4):
            key = f"{i:03d}-QAMC-{draw}"
            stage = "rounds" if draw != 1 else "pilot" if key in pilot else "extension"
            if stage != args.panel:
                continue
            text, old = first.panel.original(root, key, meta, draw)
            before = first.summary(row, text, old["fields"], old["scores"])
            require(originals[key]["original"] == before, "Original grade changed")
            spec = rule.request(task, text, records, b.fill.SOURCE)
            cases[key] = (task, records, text, spec, row, before)
    jobs = {k: b.fill.sha([LOCK, k, cases[k]]) for k in sorted(cases, key=lambda k: b.fill.sha([NAME, k]))}
    require(len(jobs) == STAGES[args.panel], "Changed roster")
    print(LOCK, b.fill.sha(jobs), len(jobs), flush=True)
    return full, cases, jobs


def evaluate(c, key, case, full):
    task, records, text, spec, row, before = case
    raw = first.panel.joint.editor(c, NAME + "/" + key, spec)
    try:
        edit = rule.compile_edits(task, text, records, raw)
    except (ValueError, TypeError):
        return dict(answer=b.fill.sha(text), outcome="invalid", edits=0, rejected=0, result=before)
    answer = rule.render(task, text, records, edit)
    if answer == text:
        result = before
        outcome = "withheld" if edit.replacements or edit.rejected else "keep"
    else:
        fields, ratings = first.panel.lp.judge(full, row, answer, c)
        require(len(fields) == 6, "Incomplete rating")
        result = first.summary(row, answer, fields, ratings)
        outcome = "changed"
    return dict(answer=b.fill.sha(answer), outcome=outcome, edits=len(edit.replacements),
                rejected=edit.rejected, result=result)


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--panel", choices=STAGES, required=True)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    full, cases, jobs = prepare(args)
    name = NAME + "-" + args.panel
    run_jobs(args, name, jobs, lambda c, k: evaluate(c, k, cases[k], full))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, digest in jobs.items():
            receipt = json.loads((args.out / name / (key + ".json")).read_bytes())
            require(receipt.pop("input") == digest and receipt.pop("policy") == FINGERPRINT,
                    "Stale receipt")
            receipt.pop("answer")
            rows[key] = receipt
        b.fill.save(args.save, dict(version=LOCK, panel=args.panel, rows=rows))
