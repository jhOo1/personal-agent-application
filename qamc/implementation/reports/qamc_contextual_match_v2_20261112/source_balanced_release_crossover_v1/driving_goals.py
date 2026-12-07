"""Recover the nine driving development texts and the actual restriction sources."""
from contextlib import redirect_stdout
import io
from pathlib import Path
from runpy import run_path
from qamc.common import sha

here=Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    archive=run_path(str(here/"whole_answer.py"))
study=archive["study"]
cases={}
for uid,w in archive["wires"].items():
    card=study["cards"][uid]
    if card["stratum"]!="contains_C":
        continue
    ref=study["read"](study["repo"]/study["refs"][uid]["evaluation_path"])
    assert len(ref["intent_type"])==len(card["sources"])
    cases[uid]=dict(task=card["task"],restrictions=[v["text"] for k,v in zip(ref["intent_type"],card["sources"]) if k=="C"],
                    answer=archive["writers"][sha(w)]["answer"])
assert len(cases)==9
if __name__=="__main__":
    for c in cases.values():
        print(c["task"]["query"],"\n",str(c["restrictions"])[:1600],"\n",c["answer"][:3400],"\n")
