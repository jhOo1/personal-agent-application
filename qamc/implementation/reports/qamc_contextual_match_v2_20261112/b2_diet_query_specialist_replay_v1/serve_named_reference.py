"""Candidate entry point; evaluate the lexical rule before requesting a model call."""
from named_reference import named_reference
from serve import exchange, read_message, send
from serve_correspondence import correspondence, generate_bounded
from serve_scheduled import generate as scheduled


def generate(task, sources, request):
    if not correspondence(task["query"]) and named_reference(task["query"], sources):
        return generate_bounded(task, sources, request)
    return scheduled(task, sources, request)


if __name__ == "__main__":
    data = read_message()
    send({"result": generate(data["task"], data["sources"], exchange)})
