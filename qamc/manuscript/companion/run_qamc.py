"""Run the frozen QAMC generator against an OpenAI-compatible chat endpoint."""

import argparse
from hashlib import sha256
from http.client import HTTPException
import json
import math
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
ENTRY = Path("qamc/implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1")
TOKENS = ("prompt_tokens", "completion_tokens", "total_tokens")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def validate_endpoint(url):
    endpoint = urlsplit(url)
    local = endpoint.hostname in {"localhost", "127.0.0.1", "::1"}
    if (not endpoint.hostname or endpoint.username is not None or endpoint.password is not None
            or endpoint.fragment or not endpoint.path.endswith("/chat/completions")
            or not (endpoint.scheme == "https" or (local and endpoint.scheme == "http"))
            or any(c.isspace() for c in url)):
        raise ValueError("Provide a chat completions URL over HTTPS or on loopback.")


def events(response):
    data = []
    kind = ""
    for raw_line in response:
        line = raw_line.decode("utf-8").rstrip("\r\n")
        if not line:
            if data or kind == "error":
                yield kind, "\n".join(data)
            data, kind = [], ""
        elif line.startswith("data:"):
            data.append(line[5:].removeprefix(" "))
        elif line.startswith("event:"):
            kind = line[6:].removeprefix(" ")


def fetch(opener, url, key, timeout, body):
    receipt = {"status": "FAILED_DELIVERY_UNKNOWN", "answer": None,
               "returned_model": None, "usage": None}
    headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = Request(url, data=body, headers=headers, method="POST")
    parts = []
    finish = None
    try:
        with opener.open(request, timeout=timeout) as response:
            if response.headers.get_content_type() != "text/event-stream":
                return receipt
            for kind, data in events(response):
                if kind == "error":
                    return receipt
                if data == "[DONE]":
                    if finish == "length":
                        receipt["status"] = "KNOWN_LENGTH_FAILURE"
                    elif finish == "stop" and (answer := "".join(parts)).strip():
                        receipt.update(status="OK", answer=answer)
                    elif finish is not None:
                        receipt["status"] = "UNUSABLE_COMPLETION"
                    return receipt
                event = json.loads(data)
                if not isinstance(event, dict) or event.get("error") is not None:
                    return receipt
                if isinstance(event.get("model"), str):
                    receipt["returned_model"] = event["model"]
                if isinstance(usage := event.get("usage"), dict):
                    fields = {k: usage[k] for k in TOKENS
                              if type(usage.get(k)) is int and usage[k] >= 0}
                    receipt["usage"] = fields or None
                choices = event.get("choices", [])
                if not isinstance(choices, list) or len(choices) > 1:
                    return receipt
                for choice in choices:
                    if choice.get("index", 0) != 0 or finish is not None:
                        return receipt
                    delta = choice.get("delta") or {}
                    content = delta.get("content")
                    if content is not None:
                        if not isinstance(content, str):
                            return receipt
                        parts.append(content)
                    if choice.get("finish_reason") is not None:
                        finish = choice["finish_reason"]
    except HTTPError as err:
        receipt.update(status="HTTP_ERROR", http_status=err.code)
        err.close()
    except (OSError, HTTPException, ValueError, TypeError, AttributeError):
        pass
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=120, help="Connection or idle-read timeout in seconds")
    args = parser.parse_args()
    url = os.environ.get("QAMC_CHAT_COMPLETIONS_URL", "")
    key = os.environ.get("QAMC_API_KEY")
    try:
        validate_endpoint(url)
    except ValueError:
        parser.error("Set QAMC_CHAT_COMPLETIONS_URL to a chat completions endpoint over HTTPS or on loopback.")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be positive and finite.")
    try:
        inputs = json.load(sys.stdin)
    except (ValueError, UnicodeError):
        parser.error("Read a JSON task and source list on standard input.")
    if (not isinstance(inputs, dict) or not {"task", "sources"} <= inputs.keys()
            or set(inputs) - {"task", "sources", "profile_text"}
            or not isinstance(inputs["task"], dict) or not isinstance(inputs["sources"], list)):
        parser.error("Expected a task object, a sources list and optionally profile_text.")

    entry = ROOT / ENTRY if (ROOT / ENTRY).is_dir() else ROOT.parents[2] / ENTRY
    sys.path.insert(0, str(entry))
    from entry_render import generate

    opener = build_opener(ProxyHandler({}), NoRedirect())
    stages = []

    def dispatch(stage, wire):
        body = json.dumps(wire, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        if wire.get("stream") is not True:
            raise ValueError("The frozen generator was expected to request a stream.")
        receipt = fetch(opener, url, key, args.timeout, body)
        stages.append({"stage": stage, "request_sha256": sha256(body).hexdigest(),
                       **{name: value for name, value in receipt.items() if name != "answer"}})
        return receipt

    result = generate(inputs["task"], inputs["sources"], dispatch, inputs.get("profile_text"))
    print(json.dumps({"result": result, "requests": stages}, ensure_ascii=False))
    return 0 if result["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
