"""Verify the pinned TAPS exact evaluator on NLSI's public validation only."""
import argparse
import ast
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import json
from io import StringIO
from pathlib import Path
import re
import string
import subprocess
from types import SimpleNamespace
from typing import Dict, List, Optional, Tuple, Union


DATA = "ff0d567adf82518a1694389d116629c980855ddb"
NLSI = "82a2b01c3c64ca6e20bba8bc50206b475c14b000"
TAPS = "c38ecf54fd25b6f92a7bd1295538fd49b6a2fc96"
FUNCTIONS = {"get_api_data", "postprocess_preds", "get_domain_kv",
             "load_json", "convert_domain_kv_to_array", "simplify_names"}


def blob(repo, commit, path):
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"],
                          check=True, capture_output=True).stdout


def run_evaluator(taps):
    utilities = blob(taps, TAPS, "src/evaluation/utils.py")
    evaluation = blob(taps, TAPS, "src/evaluation/evaluator.py")
    trees = ast.parse(utilities), ast.parse(evaluation)
    nodes = [n for n in trees[0].body if isinstance(n, ast.FunctionDef) and n.name in FUNCTIONS]
    nodes += [n for n in trees[1].body if isinstance(n, ast.ClassDef) and n.name == "Evaluation"]
    if len(nodes) != len(FUNCTIONS) + 1:
        raise ValueError("Pinned evaluator changed")
    # Only these author definitions are needed. Plotting and model libraries are unused.
    namespace = {k: globals()[k] for k in (
        "Dict", "List", "Optional", "Tuple", "Union", "string", "json", "re", "deepcopy", "defaultdict")}
    namespace["Dataset"] = list
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned_taps_scoring", "exec"), namespace)
    return namespace, {"utils_sha256": sha256(utilities).hexdigest(),
                       "scorer_sha256": sha256(evaluation).hexdigest()}


def metrics(ns, rows, predictions, locations):
    refs, candidates, _, mismatches = ns["get_api_data"](
        rows, ns["postprocess_preds"](predictions), str(locations))
    result, _ = ns["Evaluation"](ground_truth=refs, predictions=candidates, preprocess=True).get_metrics()
    return {"slot_set_exact": result["em_score"], "slot_f1": result["f1_score"],
            "different_number_of_calls": sum(mismatches)}


def gold_replay_disagreements(ns, refs, pred):
    normalize = ns["Evaluation"].process_string
    cases = []
    for gold, proposed in zip(refs, pred):
        expected = {normalize(s): s for s in gold}
        actual = {normalize(s): s for s in proposed}
        if expected.keys() != actual.keys():
            cases.append((set(expected) - set(actual), expected))
    return {"tasks": len(cases),
            "all_have_unmatched_any_literal": bool(cases) and all(
                missing and any(expected[key].endswith("=any") for key in missing)
                for missing, expected in cases),
            "all_have_unmatched_event_category": bool(cases) and all(
                any(expected[key].startswith("events_category=") for key in missing)
                for missing, expected in cases)}


def original_check(repo, rows):
    files = ("nlsi/interpret/utils.py", "nlsi/evaluation/eval.py", "experiments/scripts/analyze_evals.py")
    blobs = {name: blob(repo, NLSI, name) for name in files}
    names = {"get_domain_kv", "convert_domain_kv_to_array", "Evaluation", "get_api_data"}
    nodes = [n for source in blobs.values() for n in ast.parse(source).body
             if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    ns = {k: globals()[k] for k in ("Dict", "List", "Optional", "Tuple", "Union", "re", "string", "defaultdict")}
    ns["NLSIDatum"] = SimpleNamespace
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned_original_nlsi_scoring", "exec"), ns)
    fixtures = [SimpleNamespace(example_id=r["example_id"], api_calls=r["api_calls"],
                                pred_api_calls=r["api_calls"]) for r in rows]
    refs, pred, _, mismatches = ns["get_api_data"](fixtures)
    with redirect_stdout(StringIO()):
        overall, cases = ns["Evaluation"](ground_truth=refs, predictions=pred, preprocess=True).get_metrics()
    strict = sum(score and not differs for score, differs in zip(cases["em_scores"], mismatches))
    return {"gold_as_prediction_slot_exact_with_call_count": strict / len(rows),
            "gold_as_prediction_slot_f1": overall["f1_score"],
            "gold_replay_disagreements": gold_replay_disagreements(ns, refs, pred),
            "author_source_sha256": {name: sha256(code).hexdigest() for name, code in blobs.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_repo", type=Path)
    parser.add_argument("nlsi_repo", type=Path)
    parser.add_argument("taps_repo", type=Path)
    parser.add_argument("locations_file", type=Path,
                        help="copy of the author TAPS data/locations.json")
    args = parser.parse_args()
    data = blob(args.data_repo, DATA, "val.jsonl")
    locations = blob(args.taps_repo, TAPS, "data/locations.json")
    if args.locations_file.read_bytes() != locations:
        raise ValueError("Location normalization table changed")
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    if len(rows) != 251 or any(not row["example_id"].startswith("val_") for row in rows):
        raise ValueError("The qualification is restricted to 251 validation items")
    scopes = []
    for row in rows:
        available = {r["nl_instruction"] for r in row["all_standing_instructions"]}
        applicable = {r["nl_instruction"] for r in row["applicable_standing_instructions"]}
        scopes.append((len(available), len(applicable), applicable <= available))
    ns, pins = run_evaluator(args.taps_repo)
    checks = {"gold_as_prediction": ["\n".join(r["api_calls"]) for r in rows],
              "drop_last_call": ["\n".join(r["api_calls"][:-1]) for r in rows],
              "no_calls": [""] * len(rows)}
    refs, pred, _, _ = ns["get_api_data"](
        rows, ns["postprocess_preds"](checks["gold_as_prediction"]), str(args.locations_file))
    result = {"assigned": len(rows), "source_dialogues": len({r["metadata"]["dialogue_id"] for r in rows}),
              "data_commit": DATA, "nlsi_commit": NLSI, "taps_commit": TAPS,
              "validation_sha256": sha256(data).hexdigest(),
              "locations_sha256": sha256(locations).hexdigest(), **pins,
              "example_types": Counter(r["metadata"]["example_type"] for r in rows),
              "call_counts": Counter(len(r["api_calls"]) for r in rows),
              "mixed_profiles": sum(0 < required < all_count for all_count, required, _ in scopes),
              "non_subset_references": sum(not supported for _, _, supported in scopes),
              "smoke_only": {name: metrics(ns, rows, predictions, args.locations_file)
                             for name, predictions in checks.items()},
              "taps_gold_replay_disagreements": gold_replay_disagreements(ns, refs, pred),
              "original_qualification": original_check(args.nlsi_repo, rows),
              "new_model_calls": 0}
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
