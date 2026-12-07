"""Use the evidence-selection expert for expressly reusable work products."""
import re

REUSABLE = re.compile(r"\b(?:template|standardized|standardised|boilerplate|general-purpose)\b|模板|标准化|制式",re.I)

def dispatch(task, sources, *, selected_writer, incumbent_writer):
    writer = selected_writer if REUSABLE.search(task["query"]) else incumbent_writer
    return writer(task,sources)
