"""Offer a task-only professional default when the query defines the workplace objective."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "source_exclusion_rescue_v1"))
from exclusion_policy import generate as prior
from serve_candidate import correspondence
from serve_specialist import PROMPTS, check_capacity, core, uses_specialist

WORK = re.compile(r"同事|团队|公司|企业|员工|雇主|客户|colleagues?|coworkers?|company|employer|client", re.I)
PURPOSE = re.compile(r"商务|出差|面试|工作会议|项目交付|职业培训|business trip|business meeting|job interview|staff training", re.I)

def triggered(task):
    return (not task.get("facts") and not task.get("current_context")
            and not correspondence(task["query"]) and uses_specialist(task)
            and bool(WORK.search(task["query"]) and PURPOSE.search(task["query"])))

def generate(task, sources, request):
    if not sources or not triggered(task):
        return prior(task, sources, request)
    text = core.render(PROMPTS["empty_writer"], {"QUESTION":task["query"], "PERSONAS":"[]", "INTENTS":"None"})
    wire = core.text_request("You are a helpful assistant", text, cap=4096)
    check_capacity(wire)
    receipt = request("Writer", wire)
    status = receipt["status"]
    return dict(action="PROFESSIONAL_TASK_ONLY", status=status, answer=receipt["answer"] if status=="OK" else None,
                statuses={"Writer":status})
