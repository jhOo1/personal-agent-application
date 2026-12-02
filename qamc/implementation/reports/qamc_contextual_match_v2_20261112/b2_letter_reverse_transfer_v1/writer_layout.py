"""Build paired writer requests on the ordered, approved QAMC packet."""
import json


def writer_pair(wire, prefix):
    system, user = wire["messages"]
    packet = json.loads(user["content"])
    history = packet["history"]
    if any(set(entry) != {"memory_id", "text"} for entry in history):
        raise ValueError("Unexpected source record")
    block = "<memories>\n" + "\n".join("- " + entry["text"] for entry in history) + "\n</memories>\n"
    shared = {**packet, "history": [{"memory_id": e["memory_id"], "memory_position_1_based": pos}
                                     for pos,e in enumerate(history, 1)]}
    content = json.dumps(shared, ensure_ascii=False)
    def build(instructions):
        return {**wire, "messages": [{**system, "content": instructions + block}, {**user,"content":content}]}
    return build(system["content"] + "\n\n"), build(prefix)
