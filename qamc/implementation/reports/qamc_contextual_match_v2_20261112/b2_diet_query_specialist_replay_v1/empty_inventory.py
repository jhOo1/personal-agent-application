"""Optional serving entry for an explicitly empty list of retrieved records."""
from serve_scheduled import generate as scheduled
from serve import exchange, read_message, send


EMPTY_SELECTION = '{"preference_actions":[],"unresolved_ids":[],"use_bounds":{}}'
EMPTY_ROUTE = '{"active":[]}'


def generate(task, sources, request):
    if sources != []:
        return scheduled(task, sources, request)

    resolved = []
    def local(stage, wire):
        if stage in ("ExtensionRoute", "Selector"):
            resolved.append(stage)
            return {"status": "OK", "answer": EMPTY_ROUTE if stage == "ExtensionRoute" else EMPTY_SELECTION}
        return request(stage, wire)

    result = scheduled(task, sources, local)
    if len(resolved) != 1:
        raise ValueError("Unexpected empty-inventory dispatch")
    if "statuses" in result:
        result["statuses"] = {k: v for k, v in result["statuses"].items() if k not in resolved}
    return {**result, "locally_resolved": resolved}


if __name__ == "__main__":
    data = read_message()
    send({"result": generate(data["task"], data["sources"], exchange)})
