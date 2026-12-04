"""Dispatch public tasks to grounded generation or the protected advice specialist."""
from serve_shared_scope import generate_shared
from serve_specialist import generate_grounded, uses_specialist
from serve import exchange, read_message, send


def generate(task, sources, request):
    if sources and uses_specialist(task):
        return generate_shared(task, sources, request)
    return generate_grounded(task, sources, request)


if __name__ == "__main__":
    data = read_message()
    if set(data) != {"task", "sources"}:
        raise ValueError("Expected the current task and its fixed sources")
    send({"result": generate(data["task"], data["sources"], exchange)})
