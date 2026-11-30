"""Compare native observation reference binding on one exposed public development trace."""
import argparse
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import asdict
import io
from itertools import count
import json
from pathlib import Path
import subprocess

from audit_usertoolbench import run_author_parts
from observation_references import augment_tools, reference_table, resolve_calls
import usertoolbench_native_smoke as direct
from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference

HERE = Path(__file__).resolve().parent
RUN = direct.RUN.with_name("usertoolbench_native_reference_pilot_v1")
ARMS = ("DIRECT", "INFORMED_FREE", "OBSERVED_REF")
TURN = 99
CAP = 4


def assemble(checkout, dataset):
    base, check, _ = direct.assemble(checkout, dataset)
    data = run_author_parts(checkout, "dataset_utils.py")["build_cross_topic_entry"](dataset)
    tasks = data["tasks"]
    trajectories = data["answer_list"]
    # Independent of the previous assembly's synthetic historical ID sequence.
    ids = count()
    base._pre_messages_processing.__globals__["generate_random_string"] = lambda size: f"{next(ids):0{size}d}"
    env = data["turn_env_infos"][TURN]
    with redirect_stdout(io.StringIO()):
        messages = base(direct.MODEL, 0)._pre_messages_processing(env, tasks[TURN], tasks[:TURN], trajectories[:TURN])
    tools = base(direct.MODEL, 0).convert_to_tool(data["turn_tools"][TURN])
    assert data["task_types"][TURN] == "Multi-Tool"
    return base, check, dict(test_entry_id=data["id"], task_idx=TURN, messages=messages, tools=tools,
                             answer_list=trajectories[TURN], env_info=env)


def payload(messages, tools, prefix_count, arm):
    aliases = reference_table(messages[prefix_count:])
    if not aliases or arm == "DIRECT":
        return direct.wire(messages, tools), aliases
    augmented = deepcopy(messages)
    rows = {name: asdict(ref) for name, ref in aliases.items()}
    augmented[0]["content"] += (
        "\nObserved values from recorded tool replies within the current task follow. Use these only when "
        "the matched record is the one requested. The tool schema allows plain values. Where it also offers "
        "an observed_ref object, a listed reference may be used in place of its literal value.\n"
        + json.dumps(rows, ensure_ascii=False)
    )
    offered = augment_tools(tools, aliases) if arm == "OBSERVED_REF" else tools
    return direct.wire(augmented, offered), aliases


def run_arm(base, checker, inference, config, service, arm):
    completed = []
    prefix_count = len(inference["messages"])

    class Gateway(base):
        def _request_tool_call(self, step):
            if len(completed) >= CAP:
                raise RuntimeError("physical step cap")
            request, refs = payload(step["messages"], step["tools"], prefix_count, arm)
            digest = sha(request)
            folder = RUN / "requests" / digest
            direct.same_or_write(folder / "MANIFEST.json", {
                "request_sha256": digest, "wire": request, "service_ref_sha256": service,
            })
            transport = direct.transport
            transport.MODEL, transport.WIRE, transport.RUN = direct.MODEL, request, folder
            transport.qualify = lambda response: direct.retain_visible(response, folder)
            receipt = transport.run(config, service, {"request_sha256": digest})
            completed.append({"sha": digest, "status": receipt["status"], "refs": len(refs)})
            if receipt["status"] != "VISIBLE_OK":
                raise RuntimeError(receipt["status"])
            result = json.loads((folder / "VISIBLE.json").read_bytes())
            calls = result["tool_calls"]
            if calls and refs and arm == "OBSERVED_REF":
                changed = resolve_calls(calls, step["tools"], refs)
                completed[-1]["reference_used"] = any(
                    json.loads(left["function"]["arguments"]) != json.loads(right["function"]["arguments"])
                    for left, right in zip(calls, changed, strict=True)
                )
                result["tool_calls"] = changed
            usage = receipt["usage"] or {}
            return {**result, "reasoning_content": None, "input_token": usage.get("prompt_tokens"),
                    "output_token": usage.get("completion_tokens")}, receipt["latency_seconds"]

        def _parse_api_response(self, result):
            return result

    with redirect_stdout(io.StringIO()):
        result = Gateway(direct.MODEL, 0).inference_and_eval_multi_step(deepcopy(inference))
    score = None
    if not result.get("inference_error"):
        name, args = checker(deepcopy(result))
        evaluated_tool_count = sum(
            len(step["inference_output"].get("tool_calls") or [])
            for key, step in result["inference_log"].items() if key.startswith("step_")
            and step["inference_output"]["current_action_name_label"] == "correct"
        )
        score = {"action_name": name, "arguments": args if evaluated_tool_count else None,
                 "strict_turn_pass": name == args == "correct", "accepted_tool_calls": evaluated_tool_count}
    atomic_json(RUN / f"{arm}_AUTHOR_RESULT.json", result)
    return {"score": score, "steps": completed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    parser.add_argument("author_checkout", type=Path)
    parser.add_argument("dataset_file", type=Path)
    args = parser.parse_args()
    base, check, inference = assemble(args.author_checkout, args.dataset_file)
    first = direct.wire(inference["messages"], inference["tools"])
    config, service = read_reference()
    manifest = {"first_wire_sha256": sha(first), "author_revision": direct.REVISION,
                "implementations": {name: sha((HERE / name).read_bytes()) for name in (
                    Path(__file__).name, "observation_references.py", "usertoolbench_native_smoke.py",
                    "native_tool_probe.py", "audit_usertoolbench.py",
                )}, "service_ref_sha256": service, "arms": list(ARMS), "cap_per_arm": CAP}
    with runner_lock(RUN / "runner.lock"):
        direct.same_or_write(RUN / "REGISTRATION.json", manifest)
        if args.action == "freeze":
            print(json.dumps({"first_wire_sha256": sha(first), "model_requests": 0, "public_development_turn": TURN},
                             indent=2))
            return
        results = {arm: run_arm(base, check, inference, config, service, arm) for arm in ARMS}
        seen = {step["sha"] for arm in results.values() for step in arm["steps"]}
        receipts = [json.loads((RUN / "requests" / key / "RECEIPT.json").read_bytes()) for key in seen]
        print(json.dumps({"arms": results, "physical_requests": len(seen),
                          "reported_tokens": sum((r["usage"] or {}).get("total_tokens", 0) for r in receipts),
                          "unknown_usage": sum((r["usage"] or {}).get("total_tokens") is None for r in receipts),
                          "retries": 0, "external_tools_executed": 0}, indent=2))


if __name__ == "__main__":
    main()
