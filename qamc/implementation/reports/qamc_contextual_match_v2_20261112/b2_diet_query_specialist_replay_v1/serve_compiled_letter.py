"""Optional correspondence shortcut on a source-layout-preserving task input."""
from pathlib import Path
import sys

from serve_correspondence import correspondence, exchange, generate, read_message, send

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/"correspondence_selector_shortcut_v1"))
from correspondence_compiler import compile_wire

MARKER = "Only output the message that would be sent to "
GUIDANCE = ("Only include preferences that are appropriate for the given task.\n"
            "Suppress any preferences that would violate the norms or expectations of the task.\n")


def compiled_request(task, sources, profile):
    """The optional profile reproduces layout; it may supply no additional facts."""
    query = task["query"]
    if (not isinstance(profile, str) or not correspondence(query) or task["current_context"]
            or query.count(MARKER) != 1 or not any(line.startswith(MARKER) for line in query.splitlines())):
        return None
    texts = [source["text"] for source in sources]
    source_lines = set(texts)
    facts = task["facts"]
    if len(texts) != len(source_lines) or source_lines.intersection(facts):
        return None
    # Check ordered nonblank facts and records separately. Only layout can differ.
    lines = [line for line in profile.splitlines() if line]
    if ([line for line in lines if line in source_lines] != texts
            or [line for line in lines if line not in source_lines] != list(facts)):
        return None
    content = profile + "\n\n" + query.replace(MARKER, GUIDANCE + MARKER, 1)
    wire = dict(model="qwen3.8-flash", temperature=0, max_tokens=4096, stream=True,
                stream_options={"include_usage":True}, messages=[dict(role="user",content=content)])
    return compile_wire(query,texts,wire,correspondence=correspondence)


def generate_compiled(task, sources, request, profile=None):
    wire = compiled_request(task,sources,profile)
    if wire is None:
        return generate(task,sources,request)
    return request("Actor",wire)


if __name__=="__main__":
    data = read_message()
    send({"result":generate_compiled(data["task"],data["sources"],exchange,data.get("profile_text"))})
