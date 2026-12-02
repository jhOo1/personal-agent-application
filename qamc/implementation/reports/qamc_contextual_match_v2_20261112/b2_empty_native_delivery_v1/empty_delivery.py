"""Two terminal writers for a genuinely empty, query-only task on the fixed General-One route."""
import json

from qamc.contextual_match.rpr_appendix import render, templates

ARMS=("EMPTY_NATIVE","EMPTY_PLAIN")
SYSTEM="You are a helpful assistant"


def eligible(packet):
    """Require exactly the registered empty evidence types and representable task channels."""
    if not isinstance(packet,dict) or set(packet)!={"task","task_expert","history","uses"} or packet["history"]!=[]:
        return False
    task=packet["task"]
    if not isinstance(task,dict) or set(task)!={"query","facts","current_context"}:
        return False
    if not isinstance(task["query"],str) or not task["query"].strip() or task["facts"]!=[] or task["current_context"]!="":
        return False
    allowed={"expression":({},),"grounding":([],),"influence":({}, {"hard_gate_open":False,"positions":{}})}
    uses=packet["uses"]
    if not isinstance(uses,dict) or not all(k in allowed and v in allowed[k] for k,v in uses.items()):
        return False
    influence=uses.get("influence",{})
    return not influence or influence["hard_gate_open"] is False


def writer_options(incumbent_wire,writer_packet):
    """Return both exact requests on the changed branch or an empty mapping on inheritance."""
    msg=incumbent_wire["messages"]
    if [m["role"] for m in msg]!=["system","user"] or json.loads(msg[1]["content"])!=writer_packet:
        raise ValueError("Writer wire and permission-neutral input packet differ")
    if not eligible(writer_packet):
        return {}
    if (incumbent_wire["model"],incumbent_wire["temperature"],incumbent_wire["max_tokens"])!=("qwen3.8-flash",0,8192):
        raise ValueError("Incumbent deployment contract changed")
    query=writer_packet["task"]["query"]
    text=render(templates()["Actor"],{"QUESTION":query,"PERSONAS":"[]","INTENTS":"None"})
    def request(content):
        return {**incumbent_wire,"max_tokens":4096,"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":content}]}
    return {"EMPTY_NATIVE":request(text),"EMPTY_PLAIN":request(query)}
