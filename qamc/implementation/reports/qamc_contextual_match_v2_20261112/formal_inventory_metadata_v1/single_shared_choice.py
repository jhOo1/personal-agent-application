"""One native writing call for a single record, using the existing shared-task withdrawal rule."""
import json
from shared_scope_replay import withdraw
from serve_specialist import PROMPTS, core


def choose(task, sources, protect=True):
    if len(sources) != 1:
        raise ValueError("Single-source writer requires exactly one source")
    return "EMPTY" if withdraw(task["query"], [sources[0]["text"]], protect) else "KEEP"


def writer_request(task, sources, protect=True):
    if task["current_context"] or task["facts"]:
        raise ValueError("Native single-source contract only supports a bare query")
    arm = choose(task, sources, protect)
    text = core.render(PROMPTS["empty_writer"], dict(
        QUESTION=task["query"], PERSONAS=json.dumps([sources[0]["text"]] if arm=="KEEP" else [], ensure_ascii=False),
        INTENTS="None"))
    return arm, core.text_request("You are a helpful assistant", text, cap=4096)
