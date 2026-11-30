"""Verify a two-request native tool cycle using a locally fabricated observation."""
import argparse
import json
from pathlib import Path
import re

import native_tool_probe as probe
from native_tool_observation_probe import KNOWN_IDENTITIES, tool
from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference

RUN = probe.RUN.with_name("usertoolbench_native_tool_cycle_v1")
MODEL = "gpt-4.1"
OBJECT_ID = "fixture-blue-07"
FIRST = {
    "model": MODEL, "temperature": 0.0, "max_tokens": 4096, "stream": False,
    "tools": [tool("find_fixture", "label", "Find a fictional fixture by its color label."),
              tool("plan_using_fixture", "object_id", "Use the ID returned by the fictional lookup.")],
    "messages": [{"role": "user", "content": "Find the blue fixture first. When you receive the lookup result, "
                                            "call plan_using_fixture with its object_id."}],
}


def inspect(payload, folder, expected_name, expected_args):
    ident = payload.get("model")
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,100}", ident):
        ident = None
    choices = payload.get("choices")
    choice = choices[0] if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict) else {}
    message = choice.get("message")
    calls = message.get("tool_calls") if isinstance(message, dict) else None
    finish = choice.get("finish_reason")
    meta = {"returned_model": ident, "model_identity_supported": ident in KNOWN_IDENTITIES,
            "finish_reason": finish if finish in {"stop", "tool_calls", "length", "content_filter"} else None,
            "native_call_count": len(calls) if isinstance(calls, list) else 0}
    atomic_json(folder / "REPLY_SHAPE.json", meta)
    if not isinstance(calls, list) or len(calls) != 1 or not isinstance(calls[0], dict):
        return "NO_SINGLE_NATIVE_TOOL_CALL"
    call = calls[0]
    if call.get("type") != "function" or not isinstance(call.get("id"), str) or not re.fullmatch(
        r"[A-Za-z0-9._-]{1,100}", call["id"]
    ):
        return "INVALID_TOOL_CALL_SHAPE"
    fn = call.get("function")
    if not isinstance(fn, dict) or fn.get("name") != expected_name or not isinstance(fn.get("arguments"), str):
        return "UNEXPECTED_TOOL_OR_ARGUMENT_FORMAT"
    try:
        parsed = json.loads(fn["arguments"])
    except ValueError:
        return "INVALID_ARGUMENTS"
    if parsed != expected_args:
        return "WRONG_VALUE"
    atomic_json(folder / "VERIFIED_CALL.json", {
        "id": call["id"], "type": "function",
        "function": {"name": expected_name, "arguments": fn["arguments"]},
    })
    return "NATIVE_CALL_AND_ARGUMENTS_OK"


def stage(index, wire, name, args, config, service):
    folder = RUN / f"step{index}"
    probe.MODEL, probe.WIRE, probe.RUN = MODEL, wire, folder
    probe.qualify = lambda response: inspect(response, folder, name, args)
    spec = {"request_sha256": sha(wire), "wire": wire, "service_ref_sha256": service,
            "cycle_implementation": sha(Path(__file__).read_bytes()), "source": sha(Path(probe.__file__).read_bytes())}
    path = folder / "MANIFEST.json"
    if path.exists():
        assert json.loads(path.read_bytes()) == spec
    else:
        atomic_json(path, spec)
    receipt = probe.run(config, service, spec)
    visible = {k: v for k, v in receipt.items() if k != "service_ref_sha256"}
    info = folder / "REPLY_SHAPE.json"
    if info.exists():
        visible["reply_shape"] = json.loads(info.read_bytes())
    return visible


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    config, service = read_reference()
    with runner_lock(RUN / "runner.lock"):
        p = RUN / "REGISTRATION.json"
        frozen = {"first_request": sha(FIRST), "alias": MODEL, "service_ref_sha256": service,
                  "cycle_implementation": sha(Path(__file__).read_bytes()), "physical_cap": 2}
        if p.exists():
            assert json.loads(p.read_bytes()) == frozen
        else:
            atomic_json(p, frozen)
        if args.action == "freeze":
            print(json.dumps({"physical_requests": 0, "first_request": frozen["first_request"]}, indent=2))
            return
        first, result = stage(1, FIRST, "find_fixture", {"label": "blue"}, config, service), {}
        result["first"] = first
        if first["status"] == "NATIVE_CALL_AND_ARGUMENTS_OK":
            call = json.loads((RUN / "step1" / "VERIFIED_CALL.json").read_bytes())
            second = dict(FIRST, messages=FIRST["messages"] + [
                {"role": "assistant", "content": None, "tool_calls": [call]},
                {"role": "tool", "tool_call_id": call["id"], "content": json.dumps({"object_id": OBJECT_ID})},
            ])
            result["second"] = stage(2, second, "plan_using_fixture", {"object_id": OBJECT_ID}, config, service)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
