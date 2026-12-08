"""Apply an explicit retained presentation preference without changing the wording."""

from pathlib import Path
from runpy import run_path


_PATH = Path(__file__).resolve().parent.parent / "b2_packet_state_policy_v1/runtime_core.py"
_RENDER = run_path(str(_PATH))


def complete(task, sources, writer_wire, answer):
    message, = writer_wire["messages"]
    if message["role"] != "user":
        raise ValueError("The compiled writer requires one user message")
    lines = message["content"].splitlines()
    visible = [s for s in sources if s["text"] in lines]
    permission = {s["memory_id"]: "Use bold text for key points." for s in visible
                  if _RENDER["EMPHASIS"].search(s["text"]) and not _RENDER["NEGATED"].search(s["text"])}
    packet = dict(task=task, history=visible, uses={"expression": permission})
    rendered, positions = _RENDER["render_expression"](answer, packet)
    if positions is None:
        if rendered != answer:
            raise ValueError("Changed compiled draft without positions")
        return answer
    start, stop = positions
    if rendered[:start] + rendered[start + 2:stop + 2] + rendered[stop + 4:] != answer:
        raise ValueError("Formatter must preserve all original text")
    return rendered
