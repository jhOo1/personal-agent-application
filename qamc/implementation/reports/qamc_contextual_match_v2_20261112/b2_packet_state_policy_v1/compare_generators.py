"""Produce three paired answers while sharing identical first draws within one task."""
import hashlib
import json

from controls import generate_control, PARENT, STATIC
from generate import generate
from serve import exchange, read_message, send

CANDIDATE = "CONSENSUS_EMPTY_NATIVE"


def compare_generators(task, sources, request):
    """Use one service/draw configuration per invocation. The caller journals actual dispatches."""
    receipts = {}
    bindings = {}
    results = {}
    for method in (CANDIDATE, PARENT, STATIC):
        stages = {}
        bindings[method] = stages

        def first_draw(stage, wire):
            body = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            digest = hashlib.sha256(body).hexdigest()
            key = stage, digest
            if stage in stages:
                raise ValueError(f"Repeated logical stage for {method}: {stage}")
            if key not in receipts:
                receipts[key] = request(stage, wire)
            stages[stage] = digest
            return receipts[key]

        if method == CANDIDATE:
            results[method] = generate(task, sources, first_draw)
        else:
            results[method] = generate_control(task, sources, first_draw, method)
    return {"methods": results, "bindings": bindings, "distinct_requests": len(receipts)}


if __name__ == "__main__":
    inputs = read_message()
    if set(inputs) != {"task", "sources"}:
        raise ValueError("Expected only the task and fixed sources")
    send({"result": compare_generators(inputs["task"], inputs["sources"], exchange)})
