"""Schedule the QAMC-P paths with deferred plans and short-circuit grounded readers."""
from pathlib import Path
import sys

from serve_correspondence import correspondence, generate_bounded
from serve_shared_scope import generate_shared
from serve_specialist import uses_specialist
from serve import exchange, read_message, send
from grounded_compact import HERE as WRITER, select_writer
from generate import PROMPTS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "b2_demand_driven_readers_v1"))
from readers import generate as grounded

COMPACT = PROMPTS["writer"] + (WRITER / "compact_suffix.txt").read_text()


def generate(task, sources, request):
    if correspondence(task["query"]):
        return generate_bounded(task, sources, request)
    if sources and uses_specialist(task):
        return generate_shared(task, sources, request, defer_plan=True)

    def call(stage, wire):
        return request(stage, select_writer(wire, COMPACT) if stage == "Writer" else wire)

    return grounded(task, sources, call, first="IPE")


if __name__ == "__main__":
    data = read_message()
    send({"result": generate(data["task"], data["sources"], exchange)})
