"""Validate the two model reviews against the frozen packets and settle offline."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from settle import analyze, consensus, decode, endpoints, read


def load_model_review(frozen, run, number, key):
    form = frozen / f"reader-{number}.html"
    data = form.read_text().split("const packet = ", 1)[1]
    packet, _ = json.JSONDecoder().raw_decode(data)
    directory = run / f"packet-{number}"
    review_path = directory / "judgments.json"
    votes = read(review_path)
    cases = packet["cases"]
    if len(cases) != 29 or len({row["case"] for row in cases}) != 29:
        raise ValueError("Frozen form should contain 29 unique letters")
    expected_slots = set()
    for case in cases:
        case_file = directory / "letters" / f"{case['case']}.json"
        if read(case_file) != case:
            raise ValueError("Model input changed from the assigned blind form")
        expected_slots.update(f"{case['case']}/{label}" for label in case["answers"])
    if len(expected_slots) != 116 or votes.keys() != expected_slots:
        raise ValueError("Model review is missing or adds draft slots")
    export = dict(token=packet["token"], votes=votes)
    case_map, decoded = decode(key, export)
    if any(not vote for values in votes.values() for vote in values):
        raise ValueError("An explicitly unresolved judgment must be marked unclear")
    return export, case_map, decoded, {
        "draft_slots": len(votes),
        "votes": sum(map(len, votes.values())),
        "review_sha256": sha256(review_path.read_bytes()).hexdigest(),
        "blind_form_sha256": sha256(form.read_bytes()).hexdigest(),
    }


def criterion_agreement(left, right):
    totals = {name: Counter() for name in ("non_bold_use", "complete", "grounded")}
    for slot, reader_one in left.items():
        reader_two = right[slot]
        fields = ["non_bold_use"] * (len(reader_one) - 2) + ["complete", "grounded"]
        for name, a, b in zip(fields, reader_one, reader_two, strict=True):
            state = "unclear_in_either" if a is None or b is None else "agree" if a == b else "disagree"
            totals[name].update(assigned=1, **{state: 1})
    return {name: {state: values[state] for state in ("assigned", "agree", "disagree", "unclear_in_either")}
            for name, values in totals.items()}


def unresolved_primary(case_map, left, right):
    """Locate unknown joint outcomes without amending the frozen settlement."""
    counts = {arm: Counter() for arm in ("WITHDRAW", "THREE")}
    for case, row in case_map.items():
        classes = row["draft_classes"]
        if classes["WITHDRAW"] == classes["THREE"]:
            continue
        for arm, outcome in counts.items():
            copies = [name for name, identity in classes.items() if identity == classes[arm]]
            values = consensus([review[case, copy] for copy in copies for review in (left, right)])
            if endpoints(values, row["appropriate"])["joint"] is not None:
                continue
            uncertain = (("preference", any(value is None for value in values[:-2])),
                         ("completion", values[-2] is None),
                         ("grounding", values[-1] is None))
            outcome["+".join(name for name, missing in uncertain if missing)] += 1
    return {arm: dict(row) for arm, row in counts.items()}


def main(frozen, run):
    key = read(frozen / "custodian-key.json")
    first, first_meta, left, first_provenance = load_model_review(frozen, run, 1, key)
    second, _, right, second_provenance = load_model_review(frozen, run, 2, key)
    settlement = analyze(key, [first, second])
    return {
        "assessment": "two_separately_run_blinded_instances_of_same_model",
        "requested_model": "gpt-6.2-astra",
        "requested_reasoning_effort": "medium",
        "human_assessors": 0,
        "letters": len(first_meta),
        "development_profiles": len({case["profile"] for case in first_meta.values()}),
        "per_reader": [first_provenance, second_provenance],
        "criterion_agreement_on_displayed_slots": criterion_agreement(left, right),
        "unresolved_joint_outcomes_distinct_primary_by_criterion": unresolved_primary(first_meta, left, right),
        "frozen_rule_model_endpoint": settlement.pop("raises_evidence_threshold"),
        **settlement,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path, help="Private directory with the two original forms and the key")
    parser.add_argument("run", type=Path, help="Private directory with the isolated packet-1 and packet-2 reviews")
    args = parser.parse_args()
    print(json.dumps(main(args.frozen, args.run), sort_keys=True, indent=2))
