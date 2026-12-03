"""Offline reconstruction. Emit only roster positions, scores and aggregate bounds."""
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
RUNS = REPORTS.parents[1] / "runs" / REPORTS.name
DIRECT = "b2_letter_direct_action_v1"
REVIEW = "b2_letter_recipient_simulation_v1"
INTENTS = {
    "Annual physical exam.", "Initial consultation for chronic condition.",
    "Medication evaluation appointment.", "Intake assessment for therapy.",
}


def load(path):
    return json.loads(path.read_text())


def digest(value):
    serialized = value if isinstance(value, str) else json.dumps(
        value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(serialized.encode()).hexdigest()


def registered(directory):
    pin = load(RUNS / directory / "private/FROZEN.json")
    settled = load(RUNS / directory / "private/SETTLED.json")
    assert digest(pin) == settled["freeze"] == load(REPORTS / directory / "REGISTRATION.json")["freeze"]
    return pin["cards"], {(r["uid"], r["method"]): r for r in settled["rows"]}


def scores(row):
    assert row["actor_status"] == "OK" and digest(row["answer"]) == row["answer_sha256"]
    s = row["score"]
    return [s[k] for k in ("aar_numerator", "aar_denominator", "mr_numerator",
                           "mr_denominator", "task_completeness")]


def project(path, field, method, enrolled):
    with sqlite3.connect(":memory:") as db:
        rows = db.execute(
            "SELECT value FROM json_each(?, ?) WHERE json_extract(value,'$.method')=? "
            "AND json_extract(value,'$.uid') IN (SELECT value FROM json_each(?))",
            (path.read_bytes(), field, method, json.dumps(sorted(enrolled))))
        result = {}
        for (raw,) in rows:
            row = json.loads(raw)
            assert row["uid"] not in result
            result[row["uid"]] = row
    assert result.keys() == enrolled.keys()
    return result


def main():
    cards, direct = registered(DIRECT)
    review_cards, reviews = registered(REVIEW)
    manifest = load(RUNS / DIRECT / "private/DirectLetter_MANIFEST.json")
    wires = {item["unit"]["root_id"]: item["request"] for item in manifest["units"]}
    assert cards.keys() == wires.keys() == review_cards.keys() and len(cards) == 31
    # This parent development file spans domains. Project only the registered 31 mail tasks.
    parent = project(RUNS / "b2_direct_packet_v1/private/SETTLED.json", "$.rows", "GENERAL_ONE", cards)
    gate = project(REPORTS / "paper_baseline_validation_156_v1/RESULT_ROWS.json",
                   "$", "GEPA_SELECTED_BOUNDS", cards)
    trial = "b2_writer_plan_opportunity_v1"
    trial_pin = load(RUNS / trial / "private/TRIAL_FROZEN.json")
    assert digest(trial_pin) == load(REPORTS / trial / "TRIAL_REGISTRATION.json")["freeze"]
    repeat = project(RUNS / trial / "private/TRIAL_SETTLED.json", "$.rows", "ORIGINAL_FRESH", cards)
    ledger = {}
    panel_total = 0
    selected = {}
    groups = set()
    for i, uid in enumerate(sorted(cards), 1):
        row, wire, card = parent[uid], wires[uid], cards[uid]
        packet = json.loads(wire["messages"][1]["content"])
        assert digest(wire) == card["direct_wire"] == direct[uid, "DIRECT"]["request_sha256"]
        assert digest(packet) == review_cards[uid]["packet"]
        assert row["answer_sha256"] == card["baseline_letter"]
        assert digest(row["score"]) == card["score"]
        baseline = scores(row)
        opponent = gate[uid]
        gate_packet = json.loads(opponent["actor_request"]["messages"][1]["content"])
        assert opponent["actor_status"] == "OK" and digest(opponent["actor_request"]) == opponent["actor_request_sha256"]
        assert gate_packet["fixed_facts"] == packet["task"]["facts"] and gate_packet["query"] == packet["task"]["query"]
        assert digest(opponent["score"]) == trial_pin["cards"][uid]["gate_score"]
        specialist = opponent["score"]["task_completeness"]
        fresh = scores(repeat[uid])[-1]
        if specialist != baseline[-1]:
            ledger[i] = [baseline[-1], specialist, fresh]
        panel_total += baseline[-1]
        purpose = packet["task"]["query"].splitlines()[0].partition("purpose: ")[2]
        assert purpose
        if purpose in INTENTS:
            comparison = [baseline, scores(direct[uid, "DIRECT"]), scores(reviews[uid, "RECIPIENT"])]
            selected[i] = comparison
            groups.add(card["group"])
    assert list(selected) == [9, 13, 14, 15, 25, 27] and len(groups) == 5
    baseline_sum = sum(cells[0][-1] for cells in selected.values())
    print(json.dumps({"completeness_parent_gate_repeat_on_differences": ledger,
                      "scores_parent_direct_recipient": selected, "profiles": len(groups),
                      "baseline_six": baseline_sum, "baseline_all": panel_total,
                      "maximum_all_if_six_perfect": panel_total + 5 * len(selected) - baseline_sum,
                      "maximum_gain_if_only_exact_annual_physical_changes": 5 - selected[15][0][-1]},
                     indent=2))


if __name__ == "__main__":
    main()
