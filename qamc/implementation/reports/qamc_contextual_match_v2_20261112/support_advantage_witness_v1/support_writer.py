"""Reopen an empty writer for multiple optional sources confirmed by both readers."""
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"source_exclusion_rescue_v1"))
from exclusion_policy import generate as prior
from serve_specialist import core, PROMPTS, check_capacity

def generate(task,sources,request):
    public = core.public(task,sources)
    orders = {}
    def names(receipt):
        if receipt["status"]=="OK":
            try:
                return core.rankings(public,core.parse_object(receipt["answer"]))
            except (KeyError,TypeError,ValueError):
                pass
        return {}
    def dispatch(stage,wire):
        if stage in ("IPE","MLE"):
            receipt = request(stage,wire)
            orders[stage]=names(receipt)
            return receipt
        first=orders.get("IPE",{})
        if stage=="Writer" and sum(v=="BAC" for v in first.values())>=2 and all(v[0]!="C" for v in first.values()):
            def native(personas,intents):
                text=core.render(PROMPTS["empty_writer"],{"QUESTION":task["query"],"PERSONAS":json.dumps(personas,ensure_ascii=False),"INTENTS":intents})
                return core.text_request("You are a helpful assistant",text,cap=4096)
            if wire==native([],"None"):
                if "MLE" not in orders:
                    extra=core.text_request(PROMPTS["MLE"],public.payload())
                    check_capacity(extra)
                    orders["MLE"]=names(request("MLE",extra))
                keep=[s["text"] for s in sources if first.get(s["memory_id"])=="BAC" and orders["MLE"].get(s["memory_id"])=="BAC"]
                if len(keep)>=2:
                    wire=native(keep,"B"*len(keep))
                    check_capacity(wire)
        return request(stage,wire)
    return prior(task,sources,dispatch)
