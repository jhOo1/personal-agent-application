"""Development candidate. The caller supplies the same model transport as the anchor."""
from pathlib import Path
import sys

from delivery import deliver
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"integrated_candidate_v1"))
from entry import compiled_request, generate as anchor, exchange, read_message, send

def generate(task, sources, request, profile_text=None):
    compiled = compiled_request(task,sources,profile_text)
    expected = dict(compiled,temperature=1.0) if compiled is not None else None
    def call(stage, wire):
        result = request(stage,wire)
        if stage=="Actor" and wire==expected and result["status"]=="OK":
            return dict(result,answer=deliver(task,sources,wire,result["answer"]))
        return result
    return anchor(task,sources,call,profile_text)

if __name__=="__main__":
    data = read_message()
    send({"result":generate(data["task"],data["sources"],exchange,data.get("profile_text"))})
