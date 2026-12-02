"""Run one public task over a line-delimited request/receipt pipe."""
import json
import hashlib
import sys

from generate import generate


def read_message():
    line = sys.stdin.readline()
    if not line:
        raise EOFError("Expected an input or a receipt")
    return json.loads(line)


def send(message):
    print(json.dumps(message, ensure_ascii=False), flush=True)


def exchange(stage, wire):
    canonical = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    send({"stage": stage, "request_sha256": digest, "request": wire})
    receipt = read_message()
    if receipt.get("stage") != stage or receipt.get("request_sha256") != digest:
        raise ValueError("Receipt does not match pending stage and request")
    return receipt


if __name__ == "__main__":
    inputs = read_message()
    if set(inputs) != {"task", "sources"}:
        raise ValueError("Expected only the task and fixed sources")
    send({"result": generate(inputs["task"], inputs["sources"], exchange)})
