"""The integrated generator with a local completion of retained emphasis."""

from pathlib import Path
from runpy import run_path

from entry import adapt, compiled_request, exchange, read_message, route, send, writer_path
from entry import generate as base_generate


_FORMAT = Path(__file__).resolve().parent.parent / "benchpres_compiled_render_v1/compiled_format.py"
complete = run_path(str(_FORMAT))["complete"]


def generate(task, sources, request, profile_text=None):
    if route(task) != "correspondence":
        return base_generate(task, sources, request, profile_text)
    wire = compiled_request(task, sources, profile_text)
    if writer_path(wire, [source["text"] for source in sources]) != "compiled":
        return base_generate(task, sources, request, profile_text)

    expected = adapt(task["query"], dict(wire, temperature=1.0))

    def submit(stage, payload):
        if stage != "Actor" or payload != expected:
            raise ValueError("Compiled writer submitted an unexpected request")
        return request(stage, payload)

    result = base_generate(task, sources, submit, profile_text)
    if result["status"] != "OK" or not isinstance(result.get("answer"), str):
        return result
    delivered = complete(task, sources, expected, result["answer"])
    return result if delivered == result["answer"] else {**result, "answer": delivered}


if __name__ == "__main__":
    data = read_message()
    send({"result": generate(data["task"], data["sources"], exchange, data.get("profile_text"))})
