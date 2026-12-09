"""Validate two masked behavior reviews and emit only aggregate statistics."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from blind_behavior_packets import development_run, terminal_writer_receipts, verified_wire
from rationale_role_audit import ARMS, digest, read


OUTCOMES = ("implemented", "omitted", "contradicted", "unresolved")
DELIVERY = ("complete", "incomplete", "unresolved")


def unique_index(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate {key}")
    return result


def validated_review(directory, index, key):
    packet = unique_index(read(directory / f"reviewer_{index}.json"), "case")
    reviews = unique_index(read(directory / f"assessment_{index}.json"), "case")
    if set(packet) != set(reviews) or set(packet) != set(key):
        raise ValueError("Review or key does not cover the frozen roster")

    decoded = {}
    for case_id, case in packet.items():
        review = reviews[case_id]
        roles = {entry["source"]: entry["role"] for entry in case["assess"]}
        mandates = {int(k): v for k, v in review["task_mandates"].items()}
        if set(mandates) != set(roles) or not set(mandates.values()) <= {
            "yes", "no", "unresolved"
        }:
            raise ValueError("Missing or invalid task-only requirement check")
        identity = key[case_id]
        slots = identity["arms"]
        if (set(slots) != {"A", "B"} or set(slots.values()) != set(ARMS)
                or set(case["answers"]) != set(slots)
                or set(review["answers"]) != set(slots)):
            raise ValueError("Invalid blinded answer mapping")
        arms = {}
        for slot, outcome in review["answers"].items():
            delivery = outcome["delivery"]
            if delivery not in DELIVERY or not outcome["delivery_note"].strip():
                raise ValueError("Missing or invalid delivery finding")
            targets = unique_index(outcome["targets"], "source")
            if set(targets) != set(roles):
                raise ValueError("Invalid preference coverage")
            for target in targets.values():
                status = target["status"]
                span = target["evidence"]
                if status not in OUTCOMES or not target["note"].strip():
                    raise ValueError("Missing or invalid preference finding")
                if span is None and status in {"implemented", "contradicted"}:
                    raise ValueError("Missing verbatim evidence")
                if span is not None and (not span.strip() or span not in case["answers"][slot]):
                    raise ValueError("Nonverbatim evidence")
            arms[slots[slot]] = {
                "delivery": delivery,
                "targets": {source: row["status"] for source, row in targets.items()},
            }
        uid = identity["uid"]
        if uid in decoded:
            raise ValueError("Duplicate source in blinded map")
        decoded[uid] = {
            "roles": roles, "mandates": mandates, "arms": arms, "slots": slots,
            "frozen_input": {k: case[k] for k in ("task", "history", "assess")},
            "texts": {slots[slot]: answer for slot, answer in case["answers"].items()},
            "exposure": identity["visible_verbatim"],
        }
    counts = Counter(role for row in decoded.values() for role in row["roles"].values())
    if len(decoded) != 14 or counts != {"support": 13, "drive": 14}:
        raise ValueError("Frozen panel size or composition changed")
    return decoded


def binary(value, pass_label):
    return None if value == "unresolved" else value == pass_label


def agree(left, right):
    return left if left == right else None


def paired(rows):
    counts = Counter()
    arm_passes = Counter()
    arm_unknown = Counter()
    low = high = 0
    for row in rows:
        qamc, rp = (row[arm] for arm in ARMS)
        for arm, value in row.items():
            arm_passes[arm] += value is True
            arm_unknown[arm] += value is None
        if qamc is None or rp is None:
            counts["unknown"] += 1
        elif qamc == rp:
            counts["tie"] += 1
        else:
            counts["win" if qamc else "loss"] += 1
        low += int(qamc is True) - int(rp is not False)
        high += int(qamc is not False) - int(rp is True)
    return {
        "assigned": len(rows), "passes": dict(arm_passes), "unknown": dict(arm_unknown),
        "win_loss_tie_unknown": [counts[k] for k in ("win", "loss", "tie", "unknown")],
        "net_match_bounds": [low, high],
    }


def joint(delivery, positions):
    values = [delivery, *positions]
    return False if False in values else (None if None in values else True)


def report(inputs, consensus):
    by_role = {"support": [], "drive": []}
    delivery_rows, joint_rows = [], []
    categorical = Counter()
    exposure = Counter()
    mandated = Counter()
    for uid, first in inputs[0].items():
        reviews = [data[uid] for data in inputs]
        roles = first["roles"]
        if consensus:
            collapse = lambda values: agree(*values)
        else:
            collapse = lambda values: values[0]

        def status_for(arm, source):
            return [r["arms"][arm]["targets"][source] for r in reviews]

        role_outcomes = {}
        for source, role in roles.items():
            mandated[collapse([r["mandates"][source] for r in reviews]) or "disagreement"] += 1
            outcomes = {}
            for arm in ARMS:
                values = status_for(arm, source)
                label = collapse(values)
                categorical[(arm, role, label or "disagreement")] += 1
                outcomes[arm] = collapse([binary(v, "implemented") for v in values])
                if outcomes[arm] is False:
                    visible = "verbatim_visible" if source in first["exposure"][arm] else "not_verbatim"
                    exposure[(arm, role, visible)] += 1
            role_outcomes[source] = outcomes
            by_role[role].append(outcomes)

        delivery = {
            arm: collapse([binary(r["arms"][arm]["delivery"], "complete") for r in reviews])
            for arm in ARMS
        }
        delivery_rows.append(delivery)
        joint_rows.append({
            arm: joint(delivery[arm], [outcomes[arm] for outcomes in role_outcomes.values()])
            for arm in ARMS
        })

    def nested(counter, labels):
        return {arm: {role: {label: counter[arm, role, label] for label in labels}
                      for role in by_role} for arm in ARMS}

    return {
        "positions": {role: paired(rows) for role, rows in by_role.items()},
        "applicable": paired(by_role["support"] + by_role["drive"]),
        "delivery": paired(delivery_rows), "joint_delivery_and_preferences": paired(joint_rows),
        "realization_categories": nested(categorical, (*OUTCOMES, "disagreement")),
        "nonimplementation_and_source_visible": nested(exposure, ("verbatim_visible", "not_verbatim")),
        "task_mandates": dict(mandated),
    }


def audit_use_guidance(repo, reviews):
    run, freeze, cards = development_run(repo)
    first, second = reviews
    writers = terminal_writer_receipts(run, first)
    frozen_hashes = dict(freeze["cases"])
    totals = Counter()
    for uid, row in first.items():
        card = cards[uid]
        if digest(card) != frozen_hashes[uid]:
            raise ValueError("Source card does not match enrolled digest")
        for arm in ARMS:
            one = row["arms"][arm]["targets"]
            two = second[uid]["arms"][arm]["targets"]
            failed = {source: label for source, label in one.items()
                      if label == two[source] and label in {"omitted", "contradicted"}}
            if not failed:
                continue
            receipt = writers[uid, arm]
            wire = verified_wire(receipt, freeze["service"])
            if read(receipt.with_name("response.json"))["answer"] != row["texts"][arm]:
                raise ValueError("Final writer receipt does not match blinded answer")
            packet = json.loads(wire["messages"][-1]["content"])
            uses = packet.get("uses", {})
            policies = {p["memory_id"]: p["policy"]
                        for p in packet.get("preference_use_policy", [])}
            for source, label in failed.items():
                mid = card["sources"][source - 1]["memory_id"]
                strength = uses.get("influence", {}).get("positions", {}).get(mid)
                if strength is None:
                    strength = policies.get(mid)
                totals[(arm, row["roles"][source], label,
                        source in row["exposure"][arm], strength or "none",
                        mid in uses.get("grounding", []),
                        mid in uses.get("expression", {}))] += 1
    columns = ("arm", "role", "finding", "verbatim_visible", "writer_role",
               "grounding", "expression")
    return [dict(zip(columns, fields, strict=True), count=count)
            for fields, count in sorted(totals.items())]


def settle(directory, research_checkout=None):
    key = read(directory / "coordinator_only.json")
    reviews = [
        validated_review(directory, index, key[str(index)]) for index in (1, 2)
    ]
    first, second = reviews
    if set(first) != set(second):
        raise ValueError("Reviewer rosters differ")
    exact_position = binary_position = exact_delivery = 0
    for uid, left in first.items():
        right = second[uid]
        if (left["frozen_input"] != right["frozen_input"] or left["texts"] != right["texts"]
                or left["exposure"] != right["exposure"] or left["slots"]["A"] == right["slots"]["A"]):
            raise ValueError("Inputs are not identical and counterbalanced")
        for arm in ARMS:
            a, b = (row["arms"][arm] for row in (left, right))
            exact_delivery += a["delivery"] == b["delivery"]
            for source, label in a["targets"].items():
                other = b["targets"][source]
                exact_position += label == other
                binary_position += binary(label, "implemented") == binary(other, "implemented")
    result = {
        "agreement": {"exact_preference": [exact_position, 54],
                      "binary_preference": [binary_position, 54],
                      "exact_delivery": [exact_delivery, 28]},
        "review_1": report(reviews[:1], consensus=False),
        "review_2": report(reviews[1:], consensus=False),
        "consensus": report(reviews, consensus=True),
    }
    if research_checkout is not None:
        result["agreed_failures_by_writer_guidance"] = audit_use_guidance(research_checkout, reviews)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("audit_directory", type=Path)
    parser.add_argument("--research-checkout", type=Path)
    options = parser.parse_args()
    print(json.dumps(settle(options.audit_directory, options.research_checkout), indent=2, sort_keys=True))
