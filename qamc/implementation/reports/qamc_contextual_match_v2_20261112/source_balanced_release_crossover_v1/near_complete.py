"""Recover the three near-complete driving tasks from existing development receipts."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from runpy import run_path
from qamc.common import parse_object, sha

here=Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    archive=run_path(str(here/"whole_answer.py"))
study=archive["study"]
cases=[]
for uid,wire in archive["wires"].items():
    card=study["cards"][uid]
    if card["stratum"]!="contains_C":
        continue
    grades={}
    for arm in archive["arms"]:
        request=archive["judges"][uid,arm]
        grades[arm]=parse_object(archive["grades"][sha(request)]["answer"])
    m,n=map(int,grades["qamc"]["match"].split("/"))
    assert n==len(card["sources"])
    if n-m!=1:
        continue
    ref=study["read"](study["repo"]/study["refs"][uid]["evaluation_path"])
    cases.append(dict(query=ref["question"],labels=ref["intent_type"],sources=ref["persona"],
                      writer=wire["messages"],answer=archive["writers"][sha(wire)]["answer"],grades=grades))
assert len(cases)==3
if __name__=="__main__":
    for c in cases:
        print(c["query"],c["labels"],[c["grades"][a]["match"] for a in archive["arms"]])
        print("QAMC reason",c["grades"]["qamc"]["reason"])
        print("QAMC answer",c["answer"])
        print("Actor",c["writer"][-1]["content"])
        for arm in ("rp","memadapter"):
            print(arm+" reason",c["grades"][arm]["reason"])
