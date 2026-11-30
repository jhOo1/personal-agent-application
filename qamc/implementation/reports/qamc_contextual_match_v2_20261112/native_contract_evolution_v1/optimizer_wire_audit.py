"""Verify actual GEPA optimizer and Actor requests without exporting raw messages."""

from collections import Counter
import json
from math import isfinite
import re

import evolution_runner as core
from recover_partition_cache import OLD_PRIVATE, OLD_RUN, PRIVATE, RUN


NUMERIC_TRIAL = {"display_index", "domain_family", "aggregate", "numeric_metrics", "available"}
TRACE_EXCERPTS = {"task", "history", "original_predicted_policy", "actual_answer", "adapted_feedback"}
AUTHOR_INTENT = re.compile(r"【intent】：([ABC]+)")
CONTIGUOUS_POLICY = re.compile(r"(?<![A-Za-z])[ABC]{3,}(?![A-Za-z])")


def receipt_index(run, mode, stage, service):
    receipts = {}
    for path in sorted((run / mode).glob(f"{stage}_*/visible/*/record.json")):
        record = core.READ(path)
        request = core.READ(path.with_name("request.json"))
        unit = record["unit"]
        key = record["request_sha256"]
        if (record["reference_config_sha256"] != service or core.sha(request) != key
                or not unit["stage"].startswith(stage + "_")):
            raise ValueError("The receipt does not match its registered request and service")
        if key in receipts:
            raise ValueError("Repeated physical request in one arm and stage")
        receipts[key] = request, unit, record["status"]
    return receipts


def verify_numeric_feedback(value, path=()):
    if isinstance(value, dict):
        for key, part in value.items():
            verify_numeric_feedback(part, path + (key,))
    elif value is None or type(value) is bool or (type(value) in (int, float) and isfinite(value)):
        return
    elif path != (core.FIGURE14, "status") or value != "OK":
        raise ValueError("Optimizer feedback contains an unexpected nonnumeric value")


def trial_key(trial):
    return core.sha([trial[key] for key in ("task", "history", "original_predicted_policy")])


def excerpt_card(card):
    return {"task": card["task"], "original_predicted_policy": card["policy"],
            "history": [{"id": row["memory_id"], "text": row["text"][:390]} for row in card["shown"][:10]]}


def trace_counts(trial, card, cell):
    if not isinstance(trial["actual_answer"], str) or len(trial["actual_answer"]) > 1300:
        raise ValueError("The answer excerpt exceeds the frozen text contract")
    feedback = trial["adapted_feedback"]
    if (not isinstance(feedback, dict) or not set(feedback) <= set(card["judges"])
            or any(not isinstance(value, str) or len(value) > 700 for value in feedback.values())):
        raise ValueError("Invalid grading excerpt")
    expected = {name: row["answer"][:700] for name, row in cell["responses"].items()
                if row["status"] == "OK" and row.get("answer")}
    if trial["actual_answer"] != (cell["answer"] or "")[:1300] or feedback != expected:
        raise ValueError("Text feedback differs from the saved answer or grader response")
    stats = Counter(trace_trials_with_answer=int(bool(trial["actual_answer"])),
                    trace_trials_with_grader_excerpt=int(bool(feedback)))
    if card["domain"] != "RPEval":
        return stats
    stats["rpe_feedback_trial_rows"] += 1
    messages = card["judges"][core.DETAILED]["messages"]
    target = next((match.group(1) for msg in messages if (match := AUTHOR_INTENT.search(msg["content"]))), None)
    if target:
        rationale = feedback.get(core.DETAILED, "")
        matches = re.findall(r"(?<![A-Za-z])[ABC]{2,}(?![A-Za-z])", rationale)
        stats["rpe_trials_containing_exact_author_policy_in_detailed_excerpt"] += int(target in matches)
    return stats


def verify_proposal(request, prior, mode, train):
    meta, user = request["messages"]
    if meta != {"role": "system", "content": core.META + "\n" + core.META_EXTRA[mode]} or user["role"] != "user":
        raise ValueError("Incorrect optimization prompt for this arm")
    packet = json.loads(user["content"])
    if set(packet) != {"current_instruction", "development_trials"} or core.sha(packet["current_instruction"]) not in prior:
        raise ValueError("Unregistered parent instruction or proposal input fields")
    expected = NUMERIC_TRIAL if mode == "SCORE" else NUMERIC_TRIAL | TRACE_EXCERPTS
    instruction = core.sha(packet["current_instruction"])
    cells = {}
    possible_numeric_rows = Counter()
    path = PRIVATE / ("BASE" if instruction == core.SEED_HASH else mode) / "cells" / instruction
    for card in train.values():
        source = path / (core.sha(card["uid"]) + ".json")
        if not source.is_file():
            continue
        cell = core.READ(source)
        if cell["uid"] != card["uid"]:
            raise ValueError("Incorrect case binding for a saved feedback cell")
        numeric = {"domain_family": card["domain"], "aggregate": core.metric(card, cell["scores"]),
                   "numeric_metrics": cell["scores"], "available": cell["actor_status"] == "OK"}
        cells[card["uid"]] = cell, numeric
        possible_numeric_rows[core.sha(numeric)] += 1
    trials = packet["development_trials"]
    counts = Counter(verified_proposal_wires=1)
    used_sources = set()
    for index, trial in enumerate(trials, 1):
        if (set(trial) != expected or trial["display_index"] != index
                or trial["domain_family"] not in {"RPEval", "PersistBench"}
                or type(trial["available"]) is not bool or not isinstance(trial["aggregate"], (float, int))
                or not isfinite(trial["aggregate"])):
            raise ValueError("Unexpected fields or types in proposal feedback")
        if set(trial["numeric_metrics"]) - {core.DETAILED, core.FIGURE14, core.GPT, core.QWEN}:
            raise ValueError("Unregistered numeric grader")
        verify_numeric_feedback(trial["numeric_metrics"])
        numeric = {key: trial[key] for key in NUMERIC_TRIAL - {"display_index"}}
        numeric_hash = core.sha(numeric)
        possible_numeric_rows[numeric_hash] -= 1
        if possible_numeric_rows[numeric_hash] < 0:
            raise ValueError("A numeric feedback row cannot bind to a frozen training cell")
        counts["verified_feedback_trial_rows"] += 1
        if mode == "TRACE":
            card = train.get(trial_key(trial))
            if (card is None or card["uid"] in used_sources or card["uid"] not in cells
                    or cells[card["uid"]][1] != numeric):
                raise ValueError("A text-feedback case is outside its bound training cell")
            used_sources.add(card["uid"])
            counts.update(trace_counts(trial, card, cells[card["uid"]][0]))
    return counts


def audit_arm(plan, mode, train, allowed_cards):
    props = {path.stem: core.READ(path) for path in (PRIVATE / mode / "proposals").glob("*.json")}
    instructions = {core.SEED_HASH: core.SEED}
    for row in props.values():
        instruction = row["candidate"]["execution"]
        instructions[core.sha(instruction)] = instruction
    counts = Counter(settled_proposal_records=len(props))
    counts["unique_candidate_instructions_with_literal_policy_string"] = sum(
        bool(CONTIGUOUS_POLICY.search(text)) for key, text in instructions.items() if key != core.SEED_HASH
    )
    service = plan["service"]
    new = receipt_index(RUN, mode, "Mutation", service)
    old = receipt_index(OLD_RUN, mode, "Mutation", service)
    for key in sorted(props):
        wire, unit, _ = new[key] if key in new else old[key]
        if unit["root_id"] != key or unit["method"] != mode:
            raise ValueError("Mutation receipt does not match its registered arm")
        counts.update(verify_proposal(wire, instructions, mode, train))
        counts["exact_legacy_proposal_reuses"] += int(key not in new)
    counts["unsettled_new_mutation_receipts"] = len(set(new) - props.keys())
    for request, unit, _ in receipt_index(RUN, mode, "Actor", service).values():
        card = allowed_cards.get(unit["root_id"])
        instruction = instructions.get(unit["method"])
        if card is None or instruction is None or request != core.original_writer(card, instruction):
            raise ValueError("Actor request changed outside its registered writer instruction")
        counts["verified_physical_actor_wires"] += 1
    return dict(counts)


def audit():
    plan = core.READ(OLD_PRIVATE / "FROZEN.json")
    registration = core.READ(PRIVATE / "CACHE_RECOVERY.json")
    if registration["original_plan_sha256"] != core.sha(plan):
        raise ValueError("The corrected run references a different original source plan")
    train = {trial_key(excerpt_card(card)): card for card in plan["splits"]["train"]}
    if len(train) != len(plan["splits"]["train"]):
        raise ValueError("Ambiguous text-feedback evidence binding")
    allowed = {card["uid"]: card for split in ("train", "frontier") for card in plan["splits"][split]}
    return {"plan_sha256": core.sha(plan), "arms": {mode: audit_arm(plan, mode, train, allowed) for mode in core.MODES},
            "verified_writer_paths": ["train", "frontier"], "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, sort_keys=True, indent=2))
