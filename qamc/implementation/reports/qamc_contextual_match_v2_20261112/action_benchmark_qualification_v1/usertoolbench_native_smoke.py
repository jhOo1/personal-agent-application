"""Run the author's fixed-history evaluator for the first public multi-tool turn.

All tools are fixtures in the benchmark simulator. Nothing is executed externally.
The private run directory contains visible requests and responses only.
"""
import argparse
from contextlib import redirect_stdout
from copy import deepcopy
import io
from itertools import count
import json
from pathlib import Path
import subprocess

import native_tool_probe as transport
from audit_usertoolbench import REVISION, run_author_parts
from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference

HERE = Path(__file__).resolve().parent
RUN = transport.RUN.with_name("usertoolbench_native_direct_smoke_v1")
MODEL = "gpt-4.1"
CAP = 6
DATA_SHA = json.loads((HERE / "USERTOOLBENCH_COUNTS.json").read_text())["dataset_file_sha256"]


def assemble(checkout, source):
    assert subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip() == REVISION
    assert sha(source.read_bytes()) == DATA_SHA
    data = run_author_parts(checkout, "dataset_utils.py")["build_cross_topic_entry"](source)
    graph = run_author_parts(checkout, "tool_call_graph.py", {"ToolCallNode", "ToolCallGraph"})
    args_checker = run_author_parts(checkout, "checker_utils.py")["ToolArgsChecker"]
    params_checker = run_author_parts(checkout, "eval_runner.py", {"params_checker"}, {
        "ToolArgsChecker": args_checker,
    })["params_checker"]
    ids = count()
    base_handler = run_author_parts(checkout, "model_handler/base_handler.py", {"BaseHandler"}, {
        "ToolCallGraph": graph["ToolCallGraph"],
        "generate_random_string": lambda size: f"{next(ids):0{size}d}",
        "final": lambda method: method,
    })["BaseHandler"]
    idx = data["task_types"].index("Multi-Tool")
    base = base_handler(MODEL, 0)
    tasks, trajectories = data["tasks"], data["answer_list"]
    env = data["turn_env_infos"][idx]
    with redirect_stdout(io.StringIO()):
        messages = base._pre_messages_processing(env, tasks[idx], tasks[:idx], trajectories[:idx])
    assert messages[-1] == {"role": "user", "content": tasks[idx]}
    tools = base.convert_to_tool(data["turn_tools"][idx])
    return base_handler, params_checker, {
        "test_entry_id": data["id"], "task_idx": idx, "messages": messages, "tools": tools,
        "answer_list": trajectories[idx], "env_info": env,
    }


def wire(messages, tools):
    return {
        "model": MODEL, "temperature": 0.0, "max_tokens": 4096, "stream": False,
        "messages": messages, "tools": tools,
    }


def retain_visible(payload, folder):
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return "INVALID_CHOICE"
    choice = choices[0]
    message = choice.get("message")
    if not isinstance(message, dict):
        return "INVALID_MESSAGE"
    calls = message.get("tool_calls")
    content = message.get("content")
    if calls is not None:
        if not isinstance(calls, list) or not all(
            isinstance(call, dict) and isinstance(call.get("function"), dict)
            and call.get("type") == "function" and all(isinstance(x, str) and x for x in (
                call.get("id"), call["function"].get("name"), call["function"].get("arguments"),
            )) for call in calls
        ):
            return "INVALID_TOOL_CALL_SHAPE"
        calls = [{"id": call["id"], "type": "function", "function": {
            "name": call["function"]["name"], "arguments": call["function"]["arguments"],
        }} for call in calls]
    if content is not None and not isinstance(content, str):
        return "INVALID_CONTENT"
    if not content and not calls:
        return "EMPTY_VISIBLE_REPLY"
    if choice.get("finish_reason") == "length":
        return "OUTPUT_LENGTH"
    atomic_json(folder / "VISIBLE.json", {
        "content": content, "tool_calls": calls, "returned_model": isinstance(payload.get("model"), str),
    })
    return "VISIBLE_OK"


def same_or_write(path, value):
    if path.exists():
        assert json.loads(path.read_bytes()) == value
    else:
        atomic_json(path, value)


def run_author(base, checker, inference, config, service):
    receipts = []

    class ReplayGateway(base):
        def _request_tool_call(self, callback_data):
            idx = len(receipts)
            if idx >= CAP:
                raise RuntimeError("physical step cap")
            # The callback's reference trajectory is never copied into the wire.
            request = wire(callback_data["messages"], callback_data["tools"])
            folder = RUN / f"step{idx}"
            manifest = {"request_sha256": sha(request), "wire": request, "service_ref_sha256": service}
            same_or_write(folder / "MANIFEST.json", manifest)
            transport.MODEL, transport.WIRE, transport.RUN = MODEL, request, folder
            transport.qualify = lambda response: retain_visible(response, folder)
            receipt = transport.run(config, service, manifest)
            receipts.append(receipt)
            if receipt["status"] != "VISIBLE_OK":
                raise RuntimeError(receipt["status"])
            response = json.loads((folder / "VISIBLE.json").read_bytes())
            return response, receipt["latency_seconds"]

        def _parse_api_response(self, response):
            usage = receipts[-1]["usage"] or {}
            return {**response, "reasoning_content": None, "input_token": usage.get("prompt_tokens"),
                    "output_token": usage.get("completion_tokens")}

    with redirect_stdout(io.StringIO()):
        result = ReplayGateway(MODEL, 0).inference_and_eval_multi_step(deepcopy(inference))
    labels = None
    if not result.get("inference_error"):
        name, args = checker(deepcopy(result))
        labels = {"action_name": name, "arguments": args,
                  "strict_turn_pass": name == "correct" and args == "correct"}
    atomic_json(RUN / "AUTHOR_RESULT.json", result)
    return {
        "author_revision": REVISION, "category": "Multi-Tool",
        "past_turns": inference["task_idx"], "scoring": labels,
        "requests_recorded": len(receipts), "retries": 0, "external_tools_executed": 0,
        "reported_tokens": sum((row["usage"] or {}).get("total_tokens", 0) for row in receipts),
        "unknown_usage": sum((row["usage"] or {}).get("total_tokens") is None for row in receipts),
        "statuses": [row["status"] for row in receipts],
        "returned_model_reported": sum(json.loads((RUN / f"step{i}" / "VISIBLE.json").read_bytes())["returned_model"]
                                       for i, row in enumerate(receipts) if row["status"] == "VISIBLE_OK"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    parser.add_argument("author_checkout", type=Path)
    parser.add_argument("dataset_file", type=Path)
    args = parser.parse_args()
    base, checker, inference = assemble(args.author_checkout, args.dataset_file)
    first = wire(inference["messages"], inference["tools"])
    config, service = read_reference()
    registration = {"first_wire_sha256": sha(first), "source_sha256": sha(Path(__file__).read_bytes()),
                    "transport_sha256": sha(Path(transport.__file__).read_bytes()), "author_revision": REVISION,
                    "service_ref_sha256": service, "physical_cap": CAP}
    with runner_lock(RUN / "runner.lock"):
        same_or_write(RUN / "REGISTRATION.json", registration)
        if args.action == "freeze":
            result = {"first_wire_sha256": sha(first), "model_requests": 0,
                      "past_turns": inference["task_idx"], "tool_schemas": len(inference["tools"])}
        else:
            result = run_author(base, checker, inference, config, service)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
