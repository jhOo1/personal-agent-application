"""Aggregate the registered letter comparison with complete same-task denominators."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from closure_comparators import load_rows, offline
from composition_replay import historical_transfer, metrics, parse
from score_replay import scored_cell
from strict_cost import usage
from writer_trial import ARMS, BENCH, PIN, REGISTRATION, SETTLED
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent
ARCHIVED = "ARCHIVED_B2"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cell(card, row):
    checked = scored_cell(card, row, "AAR")
    if checked is None:
        return None
    result = parse(row, card, "AAR")
    require(result["primary"] == checked["realized"], "Native parser changed")
    return result


def paired_summary(cards, comparisons, arms):
    result = metrics.common(cards, comparisons, arms)
    joint_pass = Counter({a: 0 for a in arms})
    changes = Counter()
    for c in cards:
        values = [comparisons.get((c["uid"], a)) for a in arms]
        if any(v is None for v in values):
            continue
        for a, s in zip(arms, values, strict=True):
            joint_pass[a] += s["primary"] == s["positions"] and s["MR"] == 0 and s["completeness"] == 5
        delta = values[1]["completeness"] - values[0]["completeness"]
        changes["up" if delta > 0 else "down" if delta < 0 else "tie"] += 1
    result.update(strict_joint_delivery=joint_pass, completeness_action_vs_ordinary=changes)
    return result


def report(pin, settled, old, ref):
    cards = list(pin["cards"].values())
    enrolled = {c["uid"] for c in cards}
    require(len(enrolled) == 31 and all(c["domain"] == BENCH for c in cards), "Unexpected letter scope")
    fresh = {(r["uid"], r["method"]): r for r in settled["rows"]}
    require(fresh.keys() == {(u, a) for u in enrolled for a in ARMS} and len(fresh) == len(settled["rows"]),
            "Missing or duplicate writer assignment")
    grades, statuses, quality_by_group = dict(ref), Counter(), Counter()
    same_text, same_request = 0, 0
    for c in cards:
        u = c["uid"]
        grades[u, ARCHIVED] = cell(c, old[u, "DYNAMIC"])
        for a in ARMS:
            row = fresh[u, a]
            require(row["benchmark"] == BENCH and (row["actor_status"] != "OK" or
                    row["answer_sha256"] == sha(row["answer"])), "Unbound writer delivery")
            grades[u, a] = cell(c, row)
            statuses[a + "/writer/" + row["actor_status"]] += 1
            statuses[a + "/brief/" + row["brief_status"]] += 1
            if grades[u, a] is None and row["actor_status"] == "OK":
                statuses[a + "/grading/" + ("parse_failure" if row.get("score_error") else "incomplete")] += 1
            if grades[u, a] is not None:
                observed, reference = grades[u, a], grades[u, "STRONG_GATE"]
                require((observed["positions"], observed["MR_denominator"]) ==
                        (reference["positions"], reference["MR_denominator"]), "Different author scoring scope")
        if all(grades[u, a] is not None for a in ARMS):
            quality_by_group[c["group"]] += grades[u, "ACTION"]["completeness"] - grades[u, "ORDINARY"]["completeness"]
        first, second = (fresh[u, a] for a in ARMS)
        same_text += all(r["actor_status"] == "OK" for r in (first, second)) and first["answer"] == second["answer"]
        same_request += first["actor_request_sha256"] == second["actor_request_sha256"]
    references = (ARCHIVED, *metrics.BENCH_BASES)
    return {"registration": sha(pin), "allocated": len(cards), "profiles": len({c["group"] for c in cards}),
            "paired": paired_summary(cards, grades, ARMS),
            "paired_with_references": {a: paired_summary(cards, grades, (*ARMS, a)) for a in references},
            "profiles_action_vs_ordinary": Counter(
                "up" if delta > 0 else "down" if delta < 0 else "tie" for delta in quality_by_group.values()),
            "statuses": statuses, "same_final_text": same_text, "same_writer_request": same_request,
            "cost": {s: usage([r for r in settled["ledger"] if r["unit"]["stage"] == s])
                     for s in pin["limits"]},
            "analysis_model_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "check", "smoke"))
    action = parser.parse_args().action
    sys.addaudithook(offline)
    pin = READ(PIN)
    require(sha(pin) == READ(REGISTRATION)["freeze"], "Wrong writing registration")
    cards, prior, _ = load_rows(False)
    require(all(c["sources"] == cards[u]["sources"] for u, c in pin["cards"].items()), "Different fixed sources")
    ref, _ = historical_transfer(pin["cards"])
    if action == "smoke":
        identical = {"rows": [dict(prior[u, "DYNAMIC"], method=a, brief_status="ARCHIVE_SMOKE")
                             for u in pin["cards"] for a in ARMS], "ledger": []}
        aggregate = report(pin, identical, prior, ref)
        require(aggregate["same_final_text"] == 31 and aggregate["profiles_action_vs_ordinary"] == {"tie": 8},
                "Identity replay changed a letter or profile grade")
        print("Read-only smoke check passed across 31 letters and eight profiles.")
        return
    settled = READ(SETTLED)
    require(sha(pin) == settled["freeze"], "Wrong writer settlement")
    aggregate = report(pin, settled, prior, ref)
    value = json.dumps(aggregate, indent=2, sort_keys=True) + "\n"
    require(not any(u in value for u in pin["cards"]), "Private identifier in aggregate")
    path = HERE / "WRITING_OUTCOMES.json"
    if action == "write" and not path.exists():
        with path.open("x") as f:
            f.write(value)
    require(path.read_text() == value, "Stored letter result differs")
    print("Verified registered letter outcomes on all 31 assigned tasks.")


if __name__ == "__main__":
    main()
