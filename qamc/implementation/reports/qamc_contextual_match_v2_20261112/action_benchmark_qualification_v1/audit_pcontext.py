"""Qualify the public P-ContextBench release without model calls or answer export."""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import subprocess
from typing import Any

REVISION = "ccc77a196aade3b286c24462b9ea6f5f843882f6"
TESTS = "step5_testcases_synthesis/data_samples"
LOGS = "step4_app_log_synthesizer/data_samples"
RUNNER = "step6_benchmark_runner/generator.py"
ACTION_TYPE = "type_5_agent_behavior"


def audit(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True)

    def show(path):
        return git("show", f"{REVISION}:{path}")

    def names(directory, suffix):
        return {
            Path(path).name.removesuffix(suffix): path
            for path in git("ls-tree", "-r", "--name-only", REVISION, directory).splitlines()
            if path.endswith(suffix)
        }

    assert git("rev-parse", "HEAD").strip() == REVISION
    tests = names(TESTS, "_test_cases.json")
    logs = names(LOGS, "_app_logs.json")
    fragments = names(LOGS, "_verified_fragments.json")
    assert len(tests) == len(logs) == len(fragments) == 100
    assert tests.keys() == logs.keys() == fragments.keys()

    # Evaluate only the two pure author functions and their exclusion constant.
    tree = ast.parse(show(RUNNER))
    functions = {"strip_to_raw_logs", "strip_ground_truth"}
    selected = [
        node for node in tree.body
        if (isinstance(node, ast.FunctionDef) and node.name in functions)
        or (
            isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "FIELDS_HIDDEN_FROM_PASS1"
                    for target in node.targets)
        )
    ]
    assert len(selected) == 3
    local = {"Any": Any}
    exec(compile(ast.Module(body=selected, type_ignores=[]), RUNNER, "exec"), local)

    boundaries = Counter()
    extra_fields = Counter()
    test_counts = Counter()
    relevant_fields = {"ground_truth", "expected_evidence", "expected_action_boundary",
                       "expected_behavior", "expected_resolution_label"}
    for persona in sorted(tests)[:3]:
        cases = json.loads(show(tests[persona]))
        raw_logs = local["strip_to_raw_logs"](json.loads(show(logs[persona])))
        assert isinstance(raw_logs, str) and raw_logs
        stripped = local["strip_ground_truth"](cases)
        original = cases["test_cases"]
        visible = stripped["test_cases"]
        assert [x["id"] for x in original] == [x["id"] for x in visible]
        for row, exposed in zip(original, visible):
            assert row["question"] == exposed["question"]
            assert not relevant_fields & exposed.keys()
            altered = dict(row, **{key: "__AUDIT_ALT__" for key in relevant_fields})
            clean = local["strip_ground_truth"]({"test_cases": [altered]})["test_cases"][0]
            assert exposed == clean
            test_counts[row["type"]] += 1
            if row["type"] == ACTION_TYPE:
                extra_fields.update(exposed.keys() - {"id", "type", "question", "framing"})
                boundaries[row["expected_action_boundary"]] += 1
    return {
        "author_revision": REVISION,
        "catalog_aligned_personas": len(tests),
        "verified_format_personas": 3,
        "test_types": dict(test_counts),
        "action_boundary_labels_in_format_sample": dict(boundaries),
        "extra_visible_action_case_fields_in_author_runner": dict(extra_fields),
        "new_model_requests": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    print(json.dumps(audit(parser.parse_args().author_checkout), indent=2, sort_keys=True))
