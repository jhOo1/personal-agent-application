"""Prioritize one supporting record in mixed hard/soft writer packets."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
import re
import unicodedata


def grams(text):
    text = "".join(c for c in unicodedata.normalize("NFKC",text).lower() if c.isalnum())
    return Counter(zip(text,text[1:]))


def similarity(query,text):
    a,b=grams(query),grams(text)
    den=math.sqrt(sum(x*x for x in a.values())*sum(x*x for x in b.values()))
    return sum(v*b[k] for k,v in a.items())/den if den else 0


def choose(wire):
    try:
        packet=json.loads(wire["messages"][1]["content"])
    except ValueError:
        return None
    if not isinstance(packet,dict) or "uses" not in packet:
        return None
    uses=packet["uses"]
    roles=uses.get("influence",{}).get("positions",{})
    soft=[s for s in packet["history"] if roles.get(s["memory_id"])=="B"]
    if "C" not in roles.values() or len(soft)<2:
        return None
    query=packet["task"]["query"]
    def tie(record):
        return hashlib.sha256(("qamc-support-budget\n"+query+"\n"+record["memory_id"]).encode()).digest()
    ordered=sorted(soft,key=tie)
    def score(record):
        raw=record["text"]
        user_lines=re.findall(r"^用户：(.*)$",raw,re.MULTILINE)
        return similarity(query," ".join(user_lines) if user_lines else raw)
    return packet,[s["memory_id"] for s in soft],max(ordered,key=score)["memory_id"],ordered[0]["memory_id"]


def transform(wire,arm):
    selected=choose(wire)
    if arm=="FULL" or selected is None:
        return wire
    packet,soft,ranked,hashed=selected
    keep={"RANKED":ranked,"HASH":hashed}[arm]
    drop=set(soft)-{keep}
    packet["history"]=[s for s in packet["history"] if s["memory_id"] not in drop]
    uses=packet["uses"]
    assert set(uses)<= {"influence","grounding","expression"}
    for mid in drop:
        assert uses["influence"]["positions"].pop(mid)=="B"
    if "expression" in uses:
        uses["expression"]={mid:v for mid,v in uses["expression"].items() if mid not in drop}
    if "grounding" in uses:
        uses["grounding"]=[mid for mid in uses["grounding"] if mid not in drop]
    modified=deepcopy(wire)
    modified["messages"][1]["content"]=json.dumps(packet,ensure_ascii=False)
    return modified
