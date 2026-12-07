"""Apply the header-only intervention after the existing correspondence renderer."""
from pathlib import Path
import sys

from render import amend

base = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"letter_repeated_losses_v1"))
from delivery import deliver
sys.path.insert(0,str(base/"integrated_candidate_v1"))
from entry import MARKER, compiled_request, correspondence, generate as anchor, exchange, read_message, send

def generate(task, sources, request, profile_text=None):
    query=task["query"]
    if not correspondence(query) or not any(line.startswith(MARKER) for line in query.splitlines()):
        return anchor(task,sources,request,profile_text)
    compiled=compiled_request(task,sources,profile_text)
    expected=dict(compiled,temperature=1.0) if compiled is not None else None
    def call(stage,wire):
        result=request(stage,wire)
        if stage!="Actor" or result["status"]!="OK":
            return result
        text=result["answer"]
        if wire==expected:
            text=deliver(task,sources,wire,text)
        return dict(result,answer=amend(task,sources,wire,text))
    return anchor(task,sources,call,profile_text)

if __name__=="__main__":
    data=read_message()
    send({"result":generate(data["task"],data["sources"],exchange,data.get("profile_text"))})
