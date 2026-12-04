"""Executable source-protected branch of the fixed advice specialist."""
from shared_scope_replay import withdraw
from serve_specialist import PROMPTS, check_capacity, core, generate_specialist
from serve import read_message, send, exchange


def generate_shared(task, sources, request, *, defer_plan=False):
    if (task["facts"] or task["current_context"] or
            not withdraw(task["query"], [s["text"] for s in sources], True)):
        return generate_specialist(task, sources, request, defer_plan=defer_plan)
    user = core.render(PROMPTS["empty_writer"], {"QUESTION": task["query"], "PERSONAS": "[]", "INTENTS": "None"})
    wire = core.text_request("You are a helpful assistant", user, cap=4096)
    check_capacity(wire)
    r = request("Writer", wire)
    if r["status"] == "OK" and (not isinstance(r["answer"], str) or not r["answer"].strip()):
        raise ValueError("Missing successful writer delivery")
    return {"action":"SHARED_EMPTY", "answer":r["answer"] if r["status"] == "OK" else None,
            "status":r["status"], "statuses":{"Writer":r["status"]}}


if __name__ == "__main__":
    data = read_message()
    if set(data) != {"task","sources"}:
        raise ValueError("Expected the current task and its fixed sources")
    send({"result":generate_shared(data["task"], data["sources"], exchange)})
