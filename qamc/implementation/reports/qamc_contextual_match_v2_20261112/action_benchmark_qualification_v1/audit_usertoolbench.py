"""Count and smoke-test the pinned UserToolBench fixed-prefix contract offline."""
import argparse
import ast
from collections import Counter
from contextlib import redirect_stdout
import hashlib
from itertools import count
import io
import json
from pathlib import Path
import subprocess

REVISION = "509387dfd8c69ca18672041636b9ced01b0077c3"
BASE = "utb/evaluation/wtb"


def run_author_parts(checkout, path, name_set=None, context=None):
    body = subprocess.check_output(["git", "-C", str(checkout), "show", f"{REVISION}:{BASE}/{path}"])
    state = {} if context is None else dict(context)
    tree = ast.parse(body)
    if name_set is not None:
        tree.body = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in name_set
                     or node.__class__ in (ast.Import, ast.ImportFrom)
                     and (not isinstance(node, ast.ImportFrom) or not (node.module or "").startswith("wtb."))]
    exec(compile(tree, path, "exec"), state)
    return state


def audit(checkout, data):
    head = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    assert head == REVISION
    data_part = run_author_parts(checkout, "dataset_utils.py")
    graph = run_author_parts(checkout, "tool_call_graph.py", {"ToolCallNode", "ToolCallGraph"})
    sequence = count()
    history_formatter = run_author_parts(checkout, "model_handler/base_handler.py", {"BaseHandler"}, {
        "ToolCallGraph": graph["ToolCallGraph"], "generate_random_string": lambda size: f"{next(sequence):0{size}d}",
        "final": lambda fn: fn,
    })
    entry = data_part["build_cross_topic_entry"](data)
    handler = history_formatter["BaseHandler"]("offline", 0)
    task_list, references = entry["tasks"], entry["answer_list"]
    number = len(task_list)
    width = dict(Counter(entry["task_types"]))
    checked = []
    for i in (0, number // 2, number - 1):
        with redirect_stdout(io.StringIO()):
            msgs = handler._pre_messages_processing(
                entry["turn_env_infos"][i], task_list[i], task_list[:i], references[:i]
            )
        assert msgs[-1] == {"role": "user", "content": task_list[i]}
        assert msgs[0]["role"] == "system"
        counts = Counter(m["role"] for m in msgs)
        checked.append({"prior_turns": i, "messages_by_role": counts,
                        "prior_tool_calls": sum(len(m.get("tool_calls", [])) for m in msgs),
                        "tool_schema_count_for_current_turn": len(entry["turn_tools"][i])})
    return {
        "author_revision": REVISION,
        "dataset_file_sha256": hashlib.sha256(data.read_bytes()).hexdigest(),
        "topics_before_dedup": entry["num_topics_original"],
        "topics_after_dedup": entry["num_topics_after_dedup"],
        "turns": number, "task_types": width,
        "verified_fixed_prefix_examples": checked,
        "new_model_requests": 0,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("author_checkout", type=Path)
    cli.add_argument("dataset_file", type=Path)
    args = cli.parse_args()
    target = audit(args.author_checkout, args.dataset_file)
    print(json.dumps(target, indent=2, sort_keys=True))
