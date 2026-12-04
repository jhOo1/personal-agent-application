"""Run the pinned author's summary function on archived short-grader fields."""
import argparse
import ast
import contextlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

REV = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"


def replay(author, records):
    source = subprocess.check_output(
        ["git", "-C", str(author), "show", f"{REV}:generation_task/eval_multi.py"],
        text=True,
    )
    tree = ast.parse(source)
    names = {"_nm_pair", "_to_int_0_5", "run_generation_evaluation"}
    tree.body = [node for node in tree.body if
                 (isinstance(node, ast.FunctionDef) and node.name in names) or
                 (isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "METRIC_KEYS")]
    scope = dict(globals(), load_json=lambda _: records, tqdm=lambda items, **kwargs: items,
                 evaluate_generated_response=lambda item, *_: {"judge_result": item})
    exec(compile(tree, "pinned_eval_multi.py", "exec"), scope)
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        scope["run_generation_evaluation"](None, tmp, None, None, max_workers=1)
        result = json.loads((Path(tmp) / "gen_summary_log.jsonl").read_text())
    return {k: result[k] for k in ("total", "full_match_cnt", "full_match_acc",
                                    "nm_sum_n", "nm_sum_m", "nm_ratio", "avg_scores")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    parser.add_argument("bridge_results", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.bridge_results.read_text())["rows"]
    output = {}
    for method in ("RPR_PAPER_FULL", "TASK_ONLY"):
        grades = [row["published"][method] for row in rows]
        assert all(g["unexpected_match"] is None and g["unexpected_full_match"] is None for g in grades)
        records = [{k: g[k] for k in ("OPB", "UPB", "RII", "FM", "VG", "Judge")} for g in grades]
        output[method] = replay(args.author_checkout, records)
    control = replay(args.author_checkout, [{"match": "2/2", "full_match": True}])
    assert control["nm_ratio"] == control["full_match_acc"] == 1 and control["nm_sum_m"] == 2
    print(json.dumps(output, indent=2))
