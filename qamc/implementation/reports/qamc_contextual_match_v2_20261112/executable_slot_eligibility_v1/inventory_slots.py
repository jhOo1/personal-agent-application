"""Offline lower-bound audit for executable argument provenance.

Author targets enter this diagnostic only. No network calls or tool execution.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

from evidence_slot import Pointer, compile_argument


def admissible(value, schema):
    return (schema.get("type") == "string" and isinstance(value, str)
            and len(value.strip()) >= 3 and value == value.strip()
            and any(c.isalpha() for c in value)
            and re.fullmatch(r"[\w\s\-\/\.,，。·]+", value)
            and not re.search(r"\d{5,}|www\.|https?://|@", value))


def possible_pointers(value, schema, evidence):
    for sid, text in evidence.items():
        for match in re.finditer(re.escape(value), text):
            start, end = match.span()
            # For Latin terms, reject matches wholly inside another word.
            if ((value[0].isascii() and value[0].isalnum() and start and text[start - 1].isascii()
                 and text[start - 1].isalnum())
                    or (value[-1].isascii() and value[-1].isalnum() and end < len(text)
                        and text[end].isascii() and text[end].isalnum())):
                continue
            pointer = Pointer(sid, start, end)
            try:
                if compile_argument(pointer, evidence, schema) == value:
                    yield pointer
            except ValueError:
                continue


def inventory(entries, checker):
    counts = Counter()
    types = Counter()
    independent = defaultdict(set)
    for entry in entries:
        texts = {}
        personas = entry["dataset_name"]
        source_topics = {}
        tool_results, clarification_replies = {}, {}
        counts.update(personas=1, released_topics=entry["num_topics_original"],
                      official_deduplicated_topics=entry["num_topics_after_dedup"])
        for turn, (task, answers, tools, meta) in enumerate(zip(
                entry["tasks"], entry["answer_list"], entry["turn_tools"], entry["turn_metadata"], strict=True)):
            counts["turns"] += 1
            types[entry["task_types"][turn]] += 1
            topic = meta["topic_id"]
            evidence = dict(texts, CUR=task)
            schema = {t["function"]["name"]: t["function"]["parameters"] for t in tools}
            counts["turns_with_authored_clarification_action"] += any(
                point["action"]["name"] == "ask_user_for_required_parameters" for point in answers)
            turn_qualified = False
            for step in answers:
                action = step["action"]
                name, args = action["name"], action["arguments"]
                if name in ("ask_user_for_required_parameters", "prepare_to_answer"):
                    continue
                counts["real_schema_reference_tool_actions"] += 1
                if name not in schema:
                    counts["reference_actions_with_missing_schema"] += 1
                    continue
                checked = checker.tool_check(tools, name, json.dumps(args, ensure_ascii=False))
                if checked != checker.CORRECT:
                    counts["reference_actions_failing_schema_check"] += 1
                    continue
                props = schema[name].get("properties", {})
                counts["declared_top_level_reference_arguments"] += len(args)
                for key, value in args.items():
                    slot = props.get(key, {})
                    if not admissible(value, slot):
                        continue
                    counts["audited_literal_string_arguments"] += 1
                    hits = {p.source for p in possible_pointers(value, slot, evidence)}
                    if "CUR" in hits:
                        counts["literal_in_current_request"] += 1
                    elif any(source_topics[h] != topic for h in hits):
                        counts["literal_in_prior_cross_topic_user_request"] += 1
                        turn_qualified = True
                        independent["personas"].add(personas)
                        independent["topics"].add((personas, topic))
                        independent["tools"].add(name)
                    elif hits:
                        counts["literal_in_prior_same_topic_user_request"] += 1
                    else:
                        counts["no_exact_literal_in_visible_user_requests"] += 1
                        if next(possible_pointers(value, slot, clarification_replies), None):
                            counts["additional_literal_in_past_synthetic_user_reply"] += 1
                        if next(possible_pointers(value, slot, tool_results), None):
                            counts["additional_literal_in_past_tool_observation"] += 1
            if turn_qualified:
                counts["turns_with_cross_topic_literal"] += 1
            key = f"past-{turn}"
            texts[key] = task
            source_topics[key] = topic
            # The author replays already completed prior nodes. Current/future
            # observations and any expected action arguments stay outside evidence.
            for index, node in enumerate(answers):
                name = node["action"]["name"]
                if name == "ask_user_for_required_parameters":
                    reply = node.get("user_input")
                    if isinstance(reply, str):
                        clarification_replies[f"reply-{turn}-{index}"] = reply
                elif name != "prepare_to_answer":
                    observed = node.get("observation")
                    if isinstance(observed, dict):
                        tool_results[f"tool-{turn}-{index}"] = json.dumps(observed, ensure_ascii=False)
    return {"counts": counts, "author_task_types": types,
            "independent_coverage_at_cross_topic_hits": {key: len(values) for key, values in independent.items()}}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("author_evaluation", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.author_evaluation.resolve()))
    from wtb.checker_utils import ToolArgsChecker
    from wtb.dataset_utils import build_cross_topic_entries

    snapshot = sorted(args.release.glob("persona*.jsonl"))
    if len(snapshot) != 10:
        raise ValueError("expected all ten published personas")
    report = inventory(build_cross_topic_entries(args.release, seed=42), ToolArgsChecker())
    report["file_sha256"] = {p.name: digest(p) for p in snapshot}
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
