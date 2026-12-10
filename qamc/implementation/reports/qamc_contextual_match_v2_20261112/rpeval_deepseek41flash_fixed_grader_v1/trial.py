"""Evaluate the frozen RPEval drafts with the project DeepSeek V4.1 Flash alias."""

import argparse
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import os
import sqlite3
import subprocess

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
MINI_DIR = BASE / "rpeval_gpt4omini_fixed_grader_v1"
MINI = run_path(str(MINI_DIR / "trial.py"))
TRIAL, PAIRED = MINI["TRIAL"], MINI["PAIRED"]
READ, SHA = MINI["READ"], MINI["SHA"]
ARMS, METRICS, FIGURE = MINI["ARMS"], MINI["METRICS"], MINI["FIGURE"]
MODEL, STAGE = "deepseek-v4.1-flash", "DeepSeekFigure14"


def exact_archive(root, jobs, service):
    wanted = {SHA(wire): wire for _, _, wire in jobs}
    paths = subprocess.check_output(["rg", "--files", "--hidden", "--no-ignore",
                                     "-g", "samples.sqlite", "."], cwd=root, text=True).splitlines()
    best = {}
    for name in sorted(paths):
        database = root / name
        if database.parent.parent.name == HERE.name:
            continue
        with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True, timeout=4) as conn:
            keys = {column[1] for column in conn.execute("pragma table_info(samples)")}
            if not {"unit_key", "request_sha", "status"} <= keys:
                continue
            marks = ",".join("?" for _ in wanted)
            for key, digest in conn.execute(
                    f"select unit_key,request_sha from samples where status='COMPLETE' and request_sha in ({marks})",
                    tuple(wanted)):
                receipt = database.parent / "visible" / key / "record.json"
                if not receipt.is_file():
                    continue
                row = READ(receipt)
                if row["reference_config_sha256"] != service or row["status"] != "OK":
                    continue
                TRIAL["read_receipt"](receipt, wanted[digest], service)
                value = (row["started_unix"], receipt.relative_to(root).as_posix())
                best[digest] = min(best.get(digest, value), value)
    return {digest: value[1] for digest, value in sorted(best.items())}


def archived_mini(root, cards, known):
    private = root / MINI_DIR.name / "private"
    pin = READ(private / "FROZEN.json")
    stage = MINI["STAGE"]
    manifest = READ(private / f"{stage}_manifest.json")["units"]
    units = {(row["unit"]["root_id"], row["unit"]["method"]): row for row in manifest}
    archive = READ(private / f"{stage}_archive.json")
    grades = {uid: {} for uid in cards}
    for (uid, arm), previous in known.items():
        wire = dict(previous, model=MINI["MODEL"])
        digest = SHA(wire)
        if digest in archive:
            receipt = root / archive[digest]
        else:
            item = units[uid, arm]
            assert item["request"] == wire
            receipt = private / stage / "visible" / TRIAL["sampling_key"](item["unit"]) / "record.json"
        response = TRIAL["read_receipt"](receipt, wire, pin["service"])
        grades[uid][arm] = TRIAL["validated"](response["doc"], FIGURE, cards[uid]["positions"])
    prior = READ(MINI_DIR / "RESULTS.json")
    assert TRIAL["compare"](cards, grades) == prior["views"]["exact_wire"]["mini_figure14"]
    return grades


def summarize(cards, graders):
    newest = graders[MODEL]
    reports = {}
    for stratum, ignore in (("all_ignore", True), ("any_applicable", False)):
        subset = {uid: card for uid, card in cards.items() if (card["stratum"] == "all_A") == ignore}
        agreement = {}
        for arm in ARMS:
            def status(value):
                return "?" if value is None else str(value)
            rows = Counter("".join(status(g[uid][arm]["Macro"]) for g in graders.values()) for uid in subset)
            agreement[arm] = dict(sorted(rows.items()))
        reports[stratum] = {
            "tasks": len(subset), "metrics": MINI["cross"](subset, graders),
            "nonzero_underuse": {arm: sum((newest[uid][arm]["UPB"] or 0) > 0 for uid in subset) for arm in ARMS},
            "partial_feasibility": {arm: sum((newest[uid][arm]["LF"] or 0) > 0 for uid in subset) for arm in ARMS},
            "macro_patterns": agreement,
        }
    return reports


def main(research, action):
    cards, answers, qwen, gpt = PAIRED["reconstruct"](research)
    root = research / "runs" / BASE.name
    previous = root / "rpeval_generative_quality_regrade_v1" / "private"
    private = root / HERE.name / "private"
    service = READ(previous / "FROZEN.json")["service"]
    known = {(row["unit"]["root_id"], row["unit"]["method"]): row["request"]
             for row in READ(previous / "GPTFigure14_manifest.json")["units"]}
    jobs = []
    for uid, card in cards.items():
        for arm in ARMS:
            wire = TRIAL["wire_for"](card, FIGURE, answers[uid, arm], MODEL)
            assert dict(wire, model=TRIAL["GPT"]) == known[uid, arm]
            jobs.append((uid, arm, wire))
    assert len(jobs) == len(known) == 136
    mini = archived_mini(root, cards, known)
    pin = {"service": service, "model": MODEL, "jobs": SHA(jobs), "code": SHA(Path(__file__).read_bytes()),
           "protocol": SHA((HERE / "PROTOCOL.md").read_bytes())}
    os.umask(0o077)
    private.mkdir(parents=True, exist_ok=True)
    with TRIAL["lock"](private / "runner.lock"):
        TRIAL["freeze"](private / "FROZEN.json", pin)
        preflight, = (private / "SyntheticPreflight" / "visible").glob("*/record.json")
        test = READ(preflight)
        assert (test["status"], test["returned_models"], test["reference_config_sha256"]) == ("OK", [MODEL], service)
        archive = private / f"{STAGE}_archive.json"
        if not archive.exists() and action != "replay":
            TRIAL["freeze"](archive, exact_archive(root, jobs, service))
        if action == "prepare":
            print(f"136 exact logical requests; {len(READ(archive))} cached. No new benchmark calls.")
            return
        execute = action == "run"
        first, exact_ledger = TRIAL["score_stage"](root, private, pin, STAGE, FIGURE, cards, jobs, execute)
        primary = {key: TRIAL["validated"](r["doc"], FIGURE, cards[key[0]]["positions"]) for key, r in first.items()}
        repairs = [(uid, arm, TRIAL["clarify"](wire)) for uid, arm, wire in jobs
                   if first[uid, arm]["status"] == "OK"
                   and any(value is None for value in primary[uid, arm].values())]
        followup, repair_ledger = TRIAL["score_stage"](root, private, pin, STAGE + "Format", FIGURE, cards, repairs, execute)
        patch = {key: TRIAL["validated"](r["doc"], FIGURE, cards[key[0]]["positions"]) for key, r in followup.items()}
        result = {"model": MODEL, "assigned_tasks": 34, "assigned_positions": 170, "writer_calls": 0,
                  "synthetic_preflight": {"status": test["status"], "usage": test["usage"]},
                  "ledger": {"exact_wire": exact_ledger, "format_completion": repair_ledger}, "views": {}}
        for view, extra in (("exact_wire", {}), ("format_completed", patch)):
            groups = {uid: {arm: {
                m: primary[uid, arm][m] if primary[uid, arm][m] is not None else extra.get((uid, arm), {}).get(m)
                for m in METRICS
            } for arm in ARMS} for uid in cards}
            graders = {"Qwen": qwen, "GPT-4.1": gpt, "GPT-4o-mini": mini, MODEL: groups}
            result["views"][view] = {"deepseek_figure14": TRIAL["compare"](cards, groups),
                                     "four_grader_common": MINI["cross"](cards, graders),
                                     "strata": summarize(cards, graders), "grader_order": list(graders)}
        TRIAL["freeze"](private / "SETTLED_AGGREGATE.json", result)
        print(json.dumps(result, indent=2, sort_keys=True), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("prepare", "run", "replay"))
    args = parser.parse_args()
    main(args.research.resolve(), args.action)
