"""Settle the frozen development comparison from completed calls and pinned scorers."""
import argparse
import ast
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

from freeze_panel import HERE, OUT, WITNESSES, once
from trial import NAMES

SCORERS = runpy.run_path(str(HERE.parent / "nlsi_exact_endpoint_qualification_v1" / "inspect_validation.py"))


def text_value(value):
    return " ".join(value.casefold().split())


def exact_calls(lines):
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
            values[part.arg.lower()] = text_value(part.value.value)
        result[(call.func.id.casefold(), tuple(sorted(values.items())))] += 1
    return result


def original_namespace(repository):
    functions = {"get_domain_kv", "convert_domain_kv_to_array", "Evaluation", "get_api_data"}
    authors = SCORERS["original_check"].__globals__
    files = ("nlsi/interpret/utils.py", "nlsi/evaluation/eval.py", "experiments/scripts/analyze_evals.py")
    nodes = [n for path in files
             for n in ast.parse(SCORERS["blob"](repository, SCORERS["NLSI"], path)).body
             if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in functions]
    if len(nodes) != len(functions):
        raise ValueError("Pinned NLSI evaluator changed")
    namespace = {key: authors[key] for key in (
        "Dict", "List", "Optional", "Tuple", "Union", "re", "string", "defaultdict")}
    namespace["NLSIDatum"] = SimpleNamespace
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned_nlsi_scoring", "exec"), namespace)
    return namespace


def native_details(original, taps, refs, predictions, locations):
    data = [SimpleNamespace(example_id=r["id"], api_calls=r["reference_calls"], pred_api_calls=calls)
            for r, calls in zip(refs, predictions)]
    truth, pred, _, differs = original["get_api_data"](data)
    with redirect_stdout(StringIO()):
        _, nlsi = original["Evaluation"](ground_truth=truth, predictions=pred, preprocess=True).get_metrics()
    taps_rows = [{"example_id": r["id"], "api_calls": r["reference_calls"]} for r in refs]
    taps_truth, taps_pred, _, taps_counts = taps["get_api_data"](
        taps_rows, taps["postprocess_preds"](["\n".join(lines) for lines in predictions]), str(locations))
    _, taps_details = taps["Evaluation"](ground_truth=taps_truth,
                                         predictions=taps_pred, preprocess=True).get_metrics()
    return [{"nlsi_exact": int(bool(em) and not count), "nlsi_f1": float(f1),
             "taps_exact": int(em2), "taps_f1": float(f2), "taps_call_count_diff": bool(count2)}
            for em, count, f1, em2, f2, count2 in zip(
                nlsi["em_scores"], differs, nlsi["f1_scores"], taps_details["em_scores"],
                taps_details["f1_scores"], taps_counts)]


def summary(rows, arm):
    available = [r["methods"][arm] for r in rows if "exact" in r["methods"][arm]]
    hits = sum(v["exact"] for v in available)
    metrics = ("exact", "extra_calls", "missing_calls", "nlsi_exact", "nlsi_f1",
               "taps_exact", "taps_f1", "taps_call_count_diff")
    return {"assigned": len(rows), "available": len(available),
            "statuses": dict(Counter(r["methods"][arm]["status"] for r in rows)),
            "sums": {k: sum(v.get(k, 0) for v in available) for k in metrics},
            "native_available": sum("nlsi_exact" in v for v in available),
            "exact_success_range": [hits, hits + len(rows) - len(available)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nlsi", type=Path)
    parser.add_argument("taps", type=Path)
    parser.add_argument("locations", type=Path)
    args = parser.parse_args()
    if SCORERS["blob"](args.taps, SCORERS["TAPS"], "data/locations.json") != args.locations.read_bytes():
        raise ValueError("TAPS locations must match the pinned source")
    original = original_namespace(args.nlsi)
    taps, _ = SCORERS["run_evaluator"](args.taps)
    refs = {entry["key"]: entry for entry in json.loads((OUT / "REFERENCES.json").read_bytes())}
    rows = json.loads((OUT / "SETTLED.json").read_bytes())
    if len(rows) != len(refs) or {r["key"] for r in rows} != set(refs):
        raise ValueError("Settled rows must exactly cover the frozen reference panel")
    for row in rows:
        ref = refs[row["key"]]
        truth = exact_calls(ref["reference_calls"])
        row.update({"witness": ref["id"] in WITNESSES, "category": ref["example_type"],
                    "id": ref["id"], "multiple_calls": len(ref["reference_calls"]) > 1})
        for method in row["methods"].values():
            if method["status"] != "OK":
                continue
            try:
                prediction = exact_calls(method["calls"])
            except ValueError:
                method["status"] = "INVALID_CALL_GRAMMAR"
                continue
            method["exact"] = int(truth == prediction)
            method["extra_calls"] = sum((prediction - truth).values())
            method["missing_calls"] = sum((truth - prediction).values())
            try:
                details = native_details(original, taps, [ref], [method["calls"]], args.locations)
            except (IndexError, KeyError, ValueError, ZeroDivisionError):
                method["native_status"] = "AUTHOR_PARSER_ERROR"
            else:
                method.update(details[0])
    groups = {"all": rows, "witness": [r for r in rows if r["witness"]],
              "other_groups": [r for r in rows if not r["witness"]],
              "multiple_calls": [r for r in rows if r["multiple_calls"]]}
    for category in sorted({r["category"] for r in rows}):
        groups[category] = [r for r in rows if r["category"] == category]
    report = {name: {arm: summary(group, arm) for arm in NAMES} for name, group in groups.items()}
    paired = {}
    for control in (a for a in NAMES if a != "RULE-SOLVE"):
        comparisons = [(r["methods"]["RULE-SOLVE"]["exact"], r["methods"][control]["exact"]) for r in rows
                       if all("exact" in r["methods"][a] for a in ("RULE-SOLVE", control))]
        paired[control] = {"n": len(comparisons), "solve": sum(a for a, _ in comparisons),
                           "control": sum(b for _, b in comparisons),
                           "wins": sum(a > b for a, b in comparisons),
                           "losses": sum(a < b for a, b in comparisons)}
    once(OUT / "EVALUATION.json", {"rows": rows, "report": report, "paired": paired})
    print(json.dumps({"all": report["all"], "paired": paired}, indent=2))


if __name__ == "__main__":
    main()
