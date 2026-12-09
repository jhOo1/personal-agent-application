"""Remove only extra copies of source text already available at the same span ID."""

import json


def single_copy_preparation(wire):
    user_message = wire["messages"][-1]
    if user_message["role"] != "user":
        raise ValueError("Expected a packet-preparation user message")
    payload = json.loads(user_message["content"])
    evidence = payload["task_and_evidence"]
    memories = []
    for memory in evidence["memories"]:
        span_id = memory["memory_id"] + ":S0"
        if "text" in memory and memory["spans"] == {span_id: memory["text"]}:
            memory = {key: value for key, value in memory.items() if key != "text"}
        memories.append(memory)
    if memories == evidence["memories"]:
        return wire
    prepared = {**payload, "task_and_evidence": {**evidence, "memories": memories}}
    message = {**user_message, "content": json.dumps(prepared, ensure_ascii=False)}
    return {**wire, "messages": [*wire["messages"][:-1], message]}
