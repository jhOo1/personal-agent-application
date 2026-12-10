"""Join archived MemGate grades to the current RPEval manuscript's fixed drafts."""
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha


REPORTS = Path(__file__).resolve().parent.parent
ARMS = ("QAMC", "RP", "MEMADAPTER", "DES2GEN_FULL")


def matched_panel(research, archive_arm="MEMGATE"):
    replay = run_path(str(REPORTS / "rpeval_generative_quality_audit_v1/replay.py"))
    read = replay["read"]
    cards, grades, answers = replay["fresh_grades"](research)
    cards = {uid: card for uid, card in cards.items() if all((uid, arm) in answers for arm in ARMS)}
    assert len(cards) == 34 and sum(row["positions"] for row in cards.values()) == 170
    root = research / "runs" / REPORTS.name
    study = root / "qwen_fixed_judge_wide_v1"
    pin = read(study / "private/FROZEN.json")
    wide = read(root / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    _, fresh_pin, _ = replay["helpers"]["development_run"](research)
    assert pin["service"] == fresh_pin["service"]

    requests = {}
    for uid, track, arm, answer_hash, old_hash, wire in pin["wires"]:
        if uid not in cards or arm != archive_arm:
            continue
        frame = cards[uid]["score_frames"][track]
        assert wide[uid]["frames"][track] == frame
        assert sha(replay["answer_slot"](frame, wire)) == answer_hash
        assert sha(dict(wire, model="gpt-4.1")) == old_hash
        requests[uid, track] = wire

    tracks = {}
    for track in replay["TRACKS"]:
        # The archived run deduplicated across methods, so join by wire, not name.
        receipts = {}
        for path in (study / track / "visible").glob("*/record.json"):
            record = read(path)
            if record["status"] == "OK":
                wire = read(path.with_name("request.json"))
                response = read(path.with_name("response.json"))
                digest = record["request_sha256"]
                assert record["reference_config_sha256"] == pin["service"]
                assert sha(wire) == digest and response["model"] == replay["MODEL"]
                assert digest not in receipts
                receipts[digest] = response["answer"]
        for _, _, record in read(study / "private" / f"{track}_ARCHIVE.json"):
            if record["status"] == "OK":
                digest = record["request_sha256"]
                assert digest not in receipts
                receipts[digest] = record["answer"]

        parsed = {
            uid: replay["grade"](receipts[sha(requests[uid, track])], track, card["positions"])
            for uid, card in cards.items()
        }
        tracks[track] = parsed
    return pin["service"], cards, grades, requests, tracks


def audit(research):
    _, cards, grades, _, tracks = matched_panel(research)
    results = {}
    for track, parsed in tracks.items():
        totals = {}
        for metric in parsed[next(iter(parsed))]:
            paired = [(uid, row[metric], grades[track][uid]["QAMC"][metric])
                      for uid, row in parsed.items()
                      if row[metric] is not None and grades[track][uid]["QAMC"][metric] is not None]
            totals[metric] = {
                "pairs": len(paired),
                "positions": sum(cards[uid]["positions"] for uid, _, _ in paired),
                "memgate": sum(value for _, value, _ in paired),
                "qamc": sum(value for _, _, value in paired),
            }
        results[track] = totals
    return {"assigned_tasks": len(cards), "new_requests": 0, "qwen": results}


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
