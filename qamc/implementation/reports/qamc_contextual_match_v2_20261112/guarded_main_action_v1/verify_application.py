"""Reconstruct the rendered arms from exactly bound historical inputs and receipts."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

EXP = run_path(str(Path(__file__).with_name("trial.py")))


def verify():
    read, sha = EXP["read"], EXP["sha"]
    cards, packets, jobs, pin = EXP["prepare"]()
    assert pin == read(EXP["PRIVATE"] / "FREEZE.json")
    for uid in cards:
        ordinary, compiled = (jobs[uid, arm] for arm in EXP["ARMS"])
        assert {k: v for k, v in ordinary.items() if k != "messages"} == {
            k: v for k, v in compiled.items() if k != "messages"
        }
        assert ordinary["messages"][1:] == compiled["messages"][1:]
    saved = read(EXP["PRIVATE"] / "SETTLED.json")
    rows = {(row["uid"], row["method"]): row for row in saved["rows"]}
    assert rows.keys() == jobs.keys()
    verified, changed = Counter(), Counter()
    unchanged_regions = 0
    for path in (EXP["RUN"] / "GuardedActor/visible").glob("*/record.json"):
        record = read(path)
        unit = record["unit"]
        key = unit["root_id"], unit["method"]
        row = rows[key]
        body = read(path.with_name("request.json"))
        assert body == jobs[key] and sha(body) == record["request_sha256"]
        verified[key[1]] += 1
        if record["status"] != "OK":
            assert row["answer"] is None
            continue
        raw = read(path.with_name("response.json"))["answer"]
        if key[1] == "FREE":
            assert row["answer"] == raw.strip()
        else:
            try:
                command = EXP["old"]["parse_object"](raw)
                reconstructed, mode = EXP["render"](command, packets[key[0]])
            except (ValueError, TypeError, KeyError):
                assert row["answer"] is None and row["disposition"] == "INVALID_COMMAND"
            else:
                assert reconstructed == row["answer"] and mode == row["disposition"]
                if mode in {"VERIFY", "REPLACE"}:
                    before, after = packets[key[0]]["draft"].split(command["block"], 1)
                    assert reconstructed.startswith(before) and reconstructed.endswith(after)
                    unchanged_regions += 1
        if row["answer"] is not None and sha(row["answer"]) != cards[key[0]]["baseline_answer_sha256"]:
            changed[key[1]] += 1
    assert sum(verified.values()) == len(jobs)
    return {"verified_requests": verified, "matched_input_pairs": len(cards), "changed_answers": changed,
            "compiled_modifications_with_unchanged_outside_regions": unchanged_regions}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
