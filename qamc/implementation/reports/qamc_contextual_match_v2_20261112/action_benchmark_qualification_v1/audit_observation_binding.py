"""Inventory exact identifier transfers in one public UserToolBench persona."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

from audit_usertoolbench import REVISION, run_author_parts

NON_ACTIONS = {"ask_user_for_required_parameters", "prepare_to_answer"}


def nested_ids(value):
    if isinstance(value, list):
        for item in value:
            yield from nested_ids(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if re.search(r"(^|[_-])(id|url|uri|uuid)$|(?:ID|Id|URL|Url|URI|Uri|Uuid)$", key):
                if type(item) is int or isinstance(item, str) and item.strip():
                    yield (type(item).__name__, item)
            yield from nested_ids(item)


def as_object(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return None
    return value


def ancestors(trace, idx):
    visited = set()
    pending = list(trace[idx]["dependency_list"])
    while pending:
        parent = pending.pop()
        if parent not in visited:
            assert 0 <= parent < len(trace) and parent != idx
            visited.add(parent)
            pending.extend(trace[parent]["dependency_list"])
    return visited


def audit(checkout, source):
    head = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    assert head == REVISION
    data = run_author_parts(checkout, "dataset_utils.py")["build_cross_topic_entry"](source)
    stats = Counter()
    for category, trace in zip(data["task_types"], data["answer_list"], strict=True):
        if category != "Multi-Tool":
            continue
        stats["multi_tool_turns"] += 1
        has_dependency, has_match = False, False
        for idx, node in enumerate(trace):
            if node["action"]["name"] in NON_ACTIONS:
                continue
            earlier = [p for p in ancestors(trace, idx) if trace[p]["action"]["name"] not in NON_ACTIONS]
            if not earlier:
                continue
            has_dependency = True
            stats["dependent_tool_calls"] += 1
            target_values = set(nested_ids(as_object(node["action"]["arguments"])))
            observed_ids = {value for p in earlier for value in nested_ids(as_object(trace[p]["observation"]))}
            if target_values:
                stats["dependent_tool_calls_with_identifier"] += 1
            if target_values & observed_ids:
                has_match = True
                stats["dependent_tool_calls_with_exact_prior_observation_identifier"] += 1
        stats["multi_tool_turns_with_explicit_tool_dependency"] += has_dependency
        stats["multi_tool_turns_with_exact_observed_identifier"] += has_match
    checker = run_author_parts(checkout, "checker_utils.py")["ToolArgsChecker"]()
    tools = [{"type": "function", "function": {
        "name": "fixture", "parameters": {"type": "object", "properties": {"item_id": {"type": "integer"}},
                                         "required": ["item_id"]},
    }}]
    reference = '{"item_id":31}'
    exact = checker.check(tools, "fixture", reference, reference)
    wrong = checker.check(tools, "fixture", '{"item_id":47}', reference)
    assert exact == "correct" and wrong != "correct"
    return {"author_revision": REVISION, "counts": dict(stats), "synthetic_checker": {
        "correct_identifier": exact, "wrong_identifier": wrong,
    }, "model_requests": 0}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("dataset_file", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.checkout, args.dataset_file), sort_keys=True, indent=2))
