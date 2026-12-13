"""Offline action matching and pinned author slot scores for NLSI."""
import argparse
import ast
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from math import isclose
from pathlib import Path
import re
import string
import tokenize
from types import SimpleNamespace
from typing import Dict, List, Optional, Tuple, Union
import warnings


def canonical_calls(lines):
    """Strict multiset from nlsi_guard_execution_v1. Never execute a call."""
    result = Counter()
    for line in lines:
        try:
            call = ast.parse(line, mode="eval").body
        except SyntaxError as exc:
            raise ValueError("Malformed action") from exc
        if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                or not re.fullmatch(r"Get[A-Za-z]+", call.func.id) or call.args):
            raise ValueError("Expected named Get action with keyword arguments")
        values = {}
        for part in call.keywords:
            if (part.arg is None or part.arg.lower() in values or not isinstance(part.value, ast.Constant)
                    or not isinstance(part.value.value, str)):
                raise ValueError("Repeated or invalid string argument")
            values[part.arg.lower()] = " ".join(part.value.value.casefold().split())
        result[(call.func.id.casefold(), tuple(sorted(values.items())))] += 1
    return result


def _without_empty_arguments(line):
    """Drop only empty comma-separated positions in a Get argument list."""
    if "\n" in line or "\r" in line:
        raise ValueError("Expected one action per line")
    removed = set()
    stack = []
    previous = None
    try:
        for token in tokenize.generate_tokens(StringIO(line).readline):
            if token.type == tokenize.ERRORTOKEN:
                raise ValueError("Invalid token")
            if token.type == tokenize.OP:
                if token.string in ("(", "[", "{"):
                    is_call = (token.string == "(" and previous is not None
                               and previous.type == tokenize.NAME
                               and re.fullmatch(r"Get[A-Za-z]+", previous.string))
                    stack.append(bool(is_call))
                elif token.string in (")", "]", "}"):
                    if not stack:
                        raise ValueError("Unbalanced delimiters")
                    stack.pop()
                elif (token.string == "," and stack and stack[-1] and previous is not None
                      and previous.type == tokenize.OP and previous.string in ("(", ",")):
                    removed.add(token.start[1])
            previous = token
    except (SyntaxError, tokenize.TokenError) as exc:
        raise ValueError("Malformed action") from exc
    return "".join(c for index, c in enumerate(line) if index not in removed)


def normalized_calls(lines):
    """Apply this same parser to gold and predictions for the primary score."""
    return canonical_calls(_without_empty_arguments(line) for line in lines)


# Exact bytes from the earlier validation-only evaluator qualification.
_LOCATIONS = "taps/data/locations.json"
_HASHES = {
    "nlsi/interpret/utils.py": "9bd7de6296a2914b8d66b2d84e321e35e3e78a7cde50c1c154a0823f33b4dada",
    "nlsi/evaluation/eval.py": "05ac3d50e587284ed371a3f60dd8e6f5fe26e4bd77ed21d6ef4af16927f51a11",
    "experiments/scripts/analyze_evals.py": "a6a815e5b01fce71217012f5035c9c13dd5c7e978a88858e1ecbcf3d7ee255cb",
    "taps/src/evaluation/utils.py": "910320d47752a133423d7d2076c3afb212656b55a3dd130841a6c300234f981d",
    "taps/src/evaluation/evaluator.py": "81f1d65451aa226d033425910f22a357f30a65078c669838c794f0091d11482f",
    _LOCATIONS: "ab5db348441aea2e124bd5e5da681c59ba5b1fbb2a2952d7195183ddf84738ef",
    "val.jsonl": "8e1740ee18740a50304da07129e3beafad45b71d469d6bdec47784b718ffc932",
}
_ORIGINAL = {
    "nlsi/interpret/utils.py": {"get_domain_kv", "convert_domain_kv_to_array"},
    "nlsi/evaluation/eval.py": {"Evaluation"},
    "experiments/scripts/analyze_evals.py": {"get_api_data"},
}
_TAPS = {
    "taps/src/evaluation/utils.py": {"get_api_data", "postprocess_preds", "get_domain_kv",
                                     "load_json", "convert_domain_kv_to_array", "simplify_names"},
    "taps/src/evaluation/evaluator.py": {"Evaluation"},
}


def _checked(root, name):
    data = (Path(root) / name).read_bytes()
    if sha256(data).hexdigest() != _HASHES[name]:
        raise ValueError(f"SHA-256 mismatch for {name}")
    return data


def _authors(root):
    """Load only pinned definitions. No upstream scripts or top-level imports run."""
    files = {p: _checked(root, p) for p in (*_ORIGINAL, *_TAPS, _LOCATIONS)}
    locations = files[_LOCATIONS].decode("utf-8")

    def open_locations(name, encoding):
        if name != _LOCATIONS or encoding != "utf-8":
            raise RuntimeError("Unexpected author file access")
        return StringIO(locations)

    def load(spec):
        nodes = []
        for name, wanted in spec.items():
            with warnings.catch_warnings():
                # Pinned regexes use legacy Python escape sequences.
                warnings.simplefilter("ignore", DeprecationWarning)
                warnings.simplefilter("ignore", SyntaxWarning)
                tree = ast.parse(files[name], filename=name)
            selected = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))
                        and n.name in wanted]
            if sorted(n.name for n in selected) != sorted(wanted):
                raise RuntimeError(f"Missing author definitions in {name}")
            nodes.extend(selected)
        ns = {k: globals()[k] for k in ("Dict", "List", "Optional", "Tuple", "Union",
                                        "re", "string", "json", "deepcopy", "defaultdict")}
        # Keep the original scorer's debug print local and silent.
        ns.update(NLSIDatum=SimpleNamespace, Dataset=list, open=open_locations,
                  print=lambda *args, **kwargs: None)
        # Only the fixed SHA-256 verified source above enters this compilation.
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "<pinned scorer>", "exec"), ns)
        return ns

    return load(_ORIGINAL), load(_TAPS)


def _one(ns, label, gold, pred):
    """Isolate row-local exceptions. Preserve author parsing and preprocessing."""
    stage = "parse"
    try:
        if label == "nlsi":
            row = SimpleNamespace(example_id="row", api_calls=gold, pred_api_calls=pred)
            refs, candidates, _, differs = ns["get_api_data"]([row])
        else:
            row = dict(example_id="row", api_calls=gold)
            processed = ns["postprocess_preds"](["\n".join(pred)])
            refs, candidates, _, differs = ns["get_api_data"]([row], processed, _LOCATIONS)
        stage = "score"
        _, details = ns["Evaluation"](ground_truth=refs, predictions=candidates,
                                       preprocess=True).get_metrics()
        mismatch = bool(differs[0])
        exact = int(bool(details["em_scores"][0]) and (label == "taps" or not mismatch))
        f1 = float(details["f1_scores"][0])
        error = None
    except (ValueError, TypeError, LookupError, AttributeError, ZeroDivisionError, re.error) as exc:
        exact = f1 = mismatch = None
        error = f"{stage}:{type(exc).__name__}"
    return {f"{label}_exact": exact, f"{label}_f1": f1,
            f"{label}_call_count_diff": mismatch, f"{label}_error": error}


def native_rows(root, gold, pred):
    """Paired list of raw call lists. Pass [] for an undelivered or invalid prediction."""
    if len(gold) != len(pred):
        raise ValueError("Gold and prediction counts differ")
    if any(not isinstance(row, list) or not all(isinstance(s, str) for s in row)
           for batch in (gold, pred) for row in batch):
        raise TypeError("Each row must be a list of action strings")
    nlsi, taps = _authors(root)
    return [{**_one(nlsi, "nlsi", g, p), **_one(taps, "taps", g, p)}
            for g, p in zip(gold, pred)]


def self_check(root):
    """Run only the public validation identity check and return aggregates."""
    rows = [json.loads(line) for line in _checked(root, "val.jsonl").splitlines() if line.strip()]
    if len(rows) != 251 or any(not r["example_id"].startswith("val_") for r in rows):
        raise ValueError("Expected 251 validation records")
    gold = [row["api_calls"] for row in rows]
    strict = normalized = 0
    for lines in gold:
        clean = normalized_calls(lines)
        if sum(clean.values()) != len(lines):
            raise ValueError("Call multiplicity changed")
        normalized += 1
        try:
            raw = canonical_calls(lines)
        except ValueError:
            continue
        if raw != clean:
            raise ValueError("Normalization changed a valid reference")
        strict += 1
    if (strict, normalized) != (239, 251):
        raise ValueError("Unexpected reference parse counts")
    scores = native_rows(root, gold, gold)
    summary = dict(rows=len(rows), strict_parsed=strict, normalized_parsed=normalized)
    for name, count, mean in (("nlsi", 236, 0.9514012118652384), ("taps", 247, 0.9974257963477555)):
        if any(s[name + "_error"] or s[name + "_call_count_diff"] for s in scores):
            raise ValueError(f"{name} self-score error or call count mismatch")
        exact = sum(s[name + "_exact"] for s in scores)
        f1 = sum(s[name + "_f1"] for s in scores) / len(scores)
        if exact != count or not isclose(f1, mean, rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"{name} self-score regression")
        summary[name + "_exact"] = exact
        summary[name + "_f1"] = f1
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(self_check(parser.parse_args().root), sort_keys=True))
