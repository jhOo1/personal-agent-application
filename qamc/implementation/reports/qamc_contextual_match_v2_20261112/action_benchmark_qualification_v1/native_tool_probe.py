"""Qualify one synthetic native tool-call reply. No function is executed."""
import argparse
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

from qamc.bace.runtime import runner_lock
from qamc.common import canonical, sha
from qamc.transport_helpers import NoRedirect, atomic_json, read_reference
from proposals.qamc_protocol_alignment.transport import numeric_usage

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / "usertoolbench_native_tool_probe_v1"
MODEL = "qwen3.8-flash"

WIRE = {
    "model": MODEL, "temperature": 0.0, "max_tokens": 4096, "stream": False,
    "messages": [{"role": "user", "content": "Use the add_numbers tool to add 13 and 29. Call the tool before replying."}],
    "tools": [{"type": "function", "function": {
        "name": "add_numbers", "description": "A synthetic fixture for adding two integers.",
        "parameters": {"type": "object", "properties": {"left": {"type": "integer"}, "right": {"type": "integer"}},
                       "required": ["left", "right"], "additionalProperties": False},
    }}],
}


def qualify(response):
    choices = response.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        return "INVALID_CHOICE"
    choice = choices[0]
    if not isinstance(choice, dict):
        return "INVALID_CHOICE"
    if response.get("model") != MODEL:
        return "MODEL_ALIAS_MISMATCH"
    message = choice.get("message")
    calls = message.get("tool_calls") if isinstance(message, dict) else None
    if choice.get("finish_reason") != "tool_calls" or not isinstance(calls, list) or len(calls) != 1:
        return "NO_VALID_NATIVE_TOOL_CALL"
    tool = calls[0]
    if not isinstance(tool, dict) or not isinstance(tool.get("id"), str) or not tool["id"]:
        return "INVALID_TOOL_ID"
    function = tool.get("function")
    if tool.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "add_numbers":
        return "UNEXPECTED_TOOL"
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, ValueError):
        return "INVALID_ARGUMENTS"
    if not isinstance(args, dict) or args.keys() != {"left", "right"}:
        return "INVALID_ARGUMENTS"
    if type(args["left"]) is not int or type(args["right"]) is not int or args != {"left": 13, "right": 29}:
        return "INVALID_ARGUMENTS"
    return "NATIVE_TOOL_CALL_OK"


def run(config, service, manifest):
    output = RUN / "RECEIPT.json"
    if output.exists():
        retained = json.loads(output.read_bytes())
        assert retained["request_sha256"] == manifest["request_sha256"]
        return retained
    receipt = {"request_sha256": manifest["request_sha256"], "service_ref_sha256": service,
               "status": "PENDING_DELIVERY_UNKNOWN", "model": MODEL, "physical_requests": 1,
               "executed_tools": 0, "automatic_retries": 0, "usage": None}
    atomic_json(output, receipt)
    started = time.monotonic()
    body = dict(WIRE, **{k: config[k] for k in ("app", "quota_id", "user_id", "access_key")})
    request = Request(config["base_url"].rstrip("/") + "/chat/completions",
                      data=canonical(body).encode(), method="POST",
                      headers={"Content-Type": "application/json", "Authorization": "Bearer " + config["api_key"]})
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        with opener.open(request, timeout=90) as response:
            receipt["http_status"] = response.status
            payload = json.loads(response.read(200_000))
        if not isinstance(payload, dict):
            raise ValueError("non-object reply")
        receipt["usage"] = numeric_usage(payload.get("usage"))
        receipt["status"] = qualify(payload)
    except HTTPError as exc:
        receipt.update(status="HTTP_ERROR", http_status=exc.code)
    except (OSError, URLError, ValueError) as exc:
        receipt.update(status="FAILED_DELIVERY_UNKNOWN", error_type=type(exc).__name__)
    finally:
        receipt["latency_seconds"] = round(time.monotonic() - started, 3)
        atomic_json(output, receipt)
    return receipt


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    with runner_lock(RUN / "runner.lock"):
        config, service = read_reference()
        spec = {"wire": WIRE, "request_sha256": sha(WIRE), "service_ref_sha256": service,
                "implementation_sha256": sha(Path(__file__).read_bytes())}
        path = RUN / "MANIFEST.json"
        if path.exists():
            assert json.loads(path.read_bytes()) == spec
        else:
            atomic_json(path, spec)
        report = {"request_sha256": spec["request_sha256"], "physical_requests": 0}
        if args.action == "run":
            report = run(config, service, spec)
        public = {k: v for k, v in report.items() if k != "service_ref_sha256"}
        print(json.dumps(public, indent=2))


if __name__ == "__main__":
    main()
