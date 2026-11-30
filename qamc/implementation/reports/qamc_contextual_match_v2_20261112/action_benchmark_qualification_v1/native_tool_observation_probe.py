"""Test one simulated tool observation followed by a native model action."""
import argparse
import json
import re
from pathlib import Path

import native_tool_probe as probe
from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference

RUN = probe.RUN.with_name("usertoolbench_native_tool_observation_v1")
MODEL = "gpt-4.1"
KNOWN_IDENTITIES = {MODEL, "gpt-4.1-2025-04-14"}
FIXTURE_ID = "fixture-green-31"


def tool(name, param, description):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {param: {"type": "string"}},
                       "required": [param], "additionalProperties": False},
    }}


WIRE = {
    "model": MODEL, "temperature": 0.0, "max_tokens": 4096, "stream": False,
    "tools": [tool("lookup_folder", "color", "Find a synthetic folder by color."),
              tool("select_folder", "folder_id", "Select a synthetic folder by observed ID. This is a fixture.")],
    "messages": [
        {"role": "user", "content": "Find the green fixture folder. Then call select_folder with the returned folder_id."},
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": "call_fixture_lookup", "type": "function",
             "function": {"name": "lookup_folder", "arguments": '{"color":"green"}'}},
        ]},
        {"role": "tool", "tool_call_id": "call_fixture_lookup", "content": '{"folder_id":"fixture-green-31"}'},
    ],
}


def inspect_reply(payload):
    identity = payload.get("model")
    if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,100}", identity):
        identity = None
    choice = (payload.get("choices") or [{}])[0]
    if not isinstance(choice, dict):
        choice = {}
    message = choice.get("message")
    calls = message.get("tool_calls") if isinstance(message, dict) else None
    calls = calls if isinstance(calls, list) else []
    finish = choice.get("finish_reason")
    finish = finish if finish in ("stop", "tool_calls", "length", "content_filter") else None
    metadata = {"returned_model": identity, "finish_reason": finish, "native_call_count": len(calls)}
    atomic_json(RUN / "REPLY_SHAPE.json", metadata)
    if identity not in KNOWN_IDENTITIES:
        return "MODEL_IDENTITY_UNQUALIFIED"
    if len(calls) != 1 or not isinstance(calls[0], dict) or calls[0].get("type") != "function":
        return "NO_SINGLE_NATIVE_TOOL_CALL"
    action = calls[0]
    if not isinstance(action.get("id"), str) or not action["id"]:
        return "INVALID_TOOL_ID"
    fn = action.get("function")
    if not isinstance(fn, dict) or fn.get("name") != "select_folder":
        return "UNEXPECTED_TOOL"
    try:
        args = json.loads(fn["arguments"])
    except (KeyError, TypeError, ValueError):
        return "INVALID_ARGUMENTS"
    return "NATIVE_OBSERVATION_BOUND" if args == {"folder_id": FIXTURE_ID} else "WRONG_OBSERVED_VALUE"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    config, service = read_reference()
    with runner_lock(RUN / "runner.lock"):
        spec = {"wire": WIRE, "request_sha256": sha(WIRE), "service_ref_sha256": service,
                "implementation": sha(Path(__file__).read_bytes()), "source": sha(Path(probe.__file__).read_bytes())}
        path = RUN / "MANIFEST.json"
        if path.exists():
            assert json.loads(path.read_bytes()) == spec
        else:
            atomic_json(path, spec)
        receipt = {"request_sha256": spec["request_sha256"], "physical_requests": 0}
        if args.action == "run":
            probe.MODEL, probe.WIRE, probe.RUN, probe.qualify = MODEL, WIRE, RUN, inspect_reply
            receipt = probe.run(config, service, spec)
        metadata = RUN / "REPLY_SHAPE.json"
        public = {k: v for k, v in receipt.items() if k != "service_ref_sha256"}
        if metadata.exists():
            public["reply_shape"] = json.loads(metadata.read_bytes())
        print(json.dumps(public, indent=2))


if __name__ == "__main__":
    main()
