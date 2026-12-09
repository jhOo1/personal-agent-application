"""Complete only the missing Qwen Judge fields for matched MemGate drafts."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference

from fresh_memgate import matched_panel

HERE = Path(__file__).resolve().parent
REGRADER = HERE.parent / "rpeval_generative_quality_regrade_v1" / "trial.py"
PROTOCOL = HERE / "MEMGATE_JUDGE_PROTOCOL.md"
TOOLS = run_path(str(REGRADER))
read, freeze, lock = (TOOLS[k] for k in ("READ", "freeze", "lock"))
score_stage = TOOLS["score_stage"]
# Share the old runner and pacer while restricting lookup to exposed sources.
score_stage.__globals__.update(HERE=HERE, ARCHIVES=(
    "qwen_fixed_judge_crossover_v1",
    "qwen_fixed_judge_wide_v1",
    "rpeval_generative_quality_regrade_v1",
    "memgate_judge_supplement_v1",
))


def judge(receipt, track, positions):
    return TOOLS["validated"](receipt.get("doc"), track, positions)["Judge"]


def complete_track(root, private, pin, track, cards, original, jobs, execute):
    tag = "MemGate" + track.removesuffix("Judge")
    first, first_count = score_stage(root, private, pin, tag, track, cards, jobs, execute)
    new_values = {u: judge(first[u, a], track, cards[u]["positions"]) for u, a, _ in jobs}
    repair = [(u, a, TOOLS["clarify"](wire)) for u, a, wire in jobs
              if first[u, a]["status"] == "OK" and new_values[u] is None]
    second, second_count = score_stage(root, private, pin, tag + "Format", track, cards, repair, execute)

    sources = Counter(original=0, exact_wire=0, format_completion=0, missing=0)
    totals = Counter()
    for uid, grade in original.items():
        totals.update({metric: value for metric, value in grade.items() if metric != "Judge"})
        value = grade["Judge"]
        source = "original"
        if value is None:
            value = new_values[uid]
            source = "exact_wire"
        if value is None:
            value = judge(second.get((uid, "MEMGATE"), {}), track, cards[uid]["positions"])
            source = "format_completion" if value is not None else "missing"
        sources[source] += 1
        if value is not None:
            totals["Judge"] += value

    known = len(cards) - sources["missing"]
    assert sources["original"] == 30 and sum(sources.values()) == 34
    return {
        "totals": dict(totals),
        "judge_tasks": known,
        "judge_bounds": [totals["Judge"], totals["Judge"] + 5 * sources["missing"]],
        "field_provenance": dict(sources),
        "ledger": {"exact_wire": first_count, "format_completion": second_count},
    }


def main(research, action):
    service, cards, _, requests, grades = matched_panel(research)
    jobs = {
        track: [(uid, "MEMGATE", requests[uid, track]) for uid in cards if rows[uid]["Judge"] is None]
        for track, rows in grades.items()
    }
    assert all(len(rows) == 4 for rows in jobs.values())
    pin = {
        "service": service,
        "rubric_source": TOOLS["AUDIT"]["AUTHOR_COMMIT"],
        "protocol_sha256": sha(PROTOCOL.read_bytes()),
        "cohort_sha256": sha([[uid, sha(card)] for uid, card in cards.items()]),
        "requests": {track: sha([[uid, sha(wire)] for uid, _, wire in rows]) for track, rows in jobs.items()},
        "original_grades": sha(grades),
        "runner_sha256": sha(REGRADER.read_bytes()),
        "replay_sha256": sha((HERE / "fresh_memgate.py").read_bytes()),
        "code_sha256": sha(Path(__file__).read_bytes()),
    }
    if action == "prepare":
        print("Verified 34 tasks and 170 positions with four missing Judge values per Qwen template.")
        return
    root = research / "runs" / HERE.parent.name
    private = root / "memgate_judge_supplement_v1" / "private"
    os.umask(0o077)
    execute = action == "run"
    if execute:
        assert read_reference()[1] == service
        private.mkdir(parents=True, exist_ok=True)
    with lock(private / "runner.lock"):
        if execute:
            freeze(private / "FROZEN.json", pin)
        else:
            assert read(private / "FROZEN.json") == pin
        results = {
            track: complete_track(root, private, pin, track, cards, original, jobs[track], execute)
            for track, original in grades.items()
        }
        result = {"assigned_tasks": 34, "positions": 170, "writer_requests": 0, "qwen": results}
        if execute:
            freeze(private / "RESULT.json", result)
        else:
            assert read(private / "RESULT.json") == result
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("prepare", "run", "replay"))
    args = parser.parse_args()
    main(args.research.resolve(), args.action)
