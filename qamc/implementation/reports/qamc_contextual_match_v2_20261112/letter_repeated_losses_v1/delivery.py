"""Apply the existing emphasis operation to letters from the frozen compiled path."""
from pathlib import Path
from runpy import run_path

base = Path(__file__).resolve().parent.parent
render = run_path(str(base/"expression_terminal_render_v1/render.py"))["render_expression"]
truncated = run_path(str(base/"compiled_letter_emphasis_v1/span_guard.py"))["reject_truncated_title"]

def deliver(task, sources, wire, answer):
    lines = set(wire["messages"][0]["content"].splitlines())
    visible = [s for s in sources if s["text"] in lines]
    approved = {s["memory_id"]:"use bold text" for s in visible if "bold text" in s["text"].lower()}
    rendered, span = render(answer, dict(task=task, history=visible, uses=dict(expression=approved)))
    if span is None or truncated(rendered):
        return answer
    i,j = span
    assert rendered == answer[:i] + "**" + answer[i:j] + "**" + answer[j:]
    return rendered
