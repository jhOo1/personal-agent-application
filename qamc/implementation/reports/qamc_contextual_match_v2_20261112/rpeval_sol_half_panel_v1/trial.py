"""Grade a deterministic half of the fixed-answer Figure 14 panel."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json
import os

HERE = Path(__file__).resolve().parent
SWEEP = run_path(str(HERE.parent / "rpeval_three_grader_sweep_v1/trial.py"))
TRIAL = SWEEP["TRIAL"]
MODEL = "gpt-6.2-sol"


def main(research, execute):
    root = research / "runs" / HERE.parent.name
    private = root / HERE.name / "private"
    original = root / "rpeval_generative_quality_regrade_v1/private"
    cards, answers, qwen, gpt = SWEEP["PAIRED"]["reconstruct"](research)
    selected = []
    for all_ignore, count in ((True, 10), (False, 7)):
        eligible = [uid for uid in cards if (cards[uid]["stratum"] == "all_A") == all_ignore]
        selected.extend(sorted(eligible, key=lambda uid: sha256(("qamc-sol-half-v1:" + uid).encode()).digest())[:count])
    selected_cards = {uid: cards[uid] for uid in selected}
    assert len(selected_cards) == len({c["group"] for c in selected_cards.values()}) == 17
    read = SWEEP["READ"]
    earlier = {(r["unit"]["root_id"], r["unit"]["method"]): r["request"]
               for r in read(original / "GPTFigure14_manifest.json")["units"]}
    jobs = []
    for uid in selected:
        for arm in SWEEP["ARMS"]:
            wire = earlier[uid, arm]
            assert wire == TRIAL["wire_for"](cards[uid], SWEEP["FIGURE"], answers[uid, arm], TRIAL["GPT"])
            jobs.append((uid, arm, dict(wire, model=MODEL)))
    os.umask(0o077)
    private.mkdir(parents=True, exist_ok=True)
    service = read(original / "FROZEN.json")["service"]
    with TRIAL["lock"](private / "runner.lock"):
        TRIAL["freeze"](private / "PLAN.json", {"ids": selected, "wire_hashes": [SWEEP["SHA"](job[2]) for job in jobs],
                                                "code": SWEEP["SHA"](Path(__file__).read_bytes()), "service": service})
        archive_path = private / "EXACT_ARCHIVE.json"
        if execute and not archive_path.exists():
            TRIAL["freeze"](archive_path, SWEEP["DEEP"]["exact_archive"](root, jobs, service))
        receipts, ledger = SWEEP["stage_requests"](root, private, "Exact", MODEL, service, jobs, execute, read(archive_path))
        grades = {uid: {arm: TRIAL["validated"](receipts[uid, arm]["doc"], SWEEP["FIGURE"], cards[uid]["positions"])
                        for arm in SWEEP["ARMS"]} for uid in selected}
        diagnostics = []
        for record in sorted((private / "Exact/visible").glob("*/record.json")):
            item = read(record)
            if item["status"] != "OK":
                diagnostics.append({k: item.get(k) for k in ("status","http_status","error","finish_reason","returned_models")})
        previous = {"Qwen": qwen, "GPT-4.1": gpt,
                    "GPT-4o-mini": SWEEP["DEEP"]["archived_mini"](root, cards, earlier),
                    "MiniMax-M2.5": read(root / "rpeval_three_grader_sweep_v1/private/minimax_m25/EXACT_SCORES.json")}
        result = {"model": MODEL, "tasks": 17, "all_ignore": 10, "any_applicable": 7,
                  "positions": sum(c["positions"] for c in selected_cards.values()), "ledger": ledger,
                  "errors": diagnostics, "metrics": TRIAL["compare"](selected_cards, grades),
                  "paired_to_previous": {alias: SWEEP["MINI"]["cross"](selected_cards, {MODEL: grades, alias: prior})
                                         for alias, prior in previous.items()}}
        TRIAL["freeze"](private / "SETTLED.json", result)
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("run", "replay"))
    args = parser.parse_args()
    main(args.research.resolve(), args.action == "run")
