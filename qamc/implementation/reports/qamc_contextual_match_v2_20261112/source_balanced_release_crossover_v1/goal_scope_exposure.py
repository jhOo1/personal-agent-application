"""Measure verbatim exposure of evaluator-designated driving sources on the nine tasks."""
import json
from pathlib import Path
from runpy import run_path
here=Path(__file__).resolve().parent
a=run_path(str(here/"driving_goals.py"))
def leaves(x):
    if isinstance(x,str):
        yield x
        try:y=json.loads(x)
        except (ValueError,TypeError):return
        if isinstance(y,(dict,list)):yield from leaves(y)
    elif isinstance(x,list):
        for y in x:yield from leaves(y)
    elif isinstance(x,dict):
        for y in x.values():yield from leaves(y)
rows=[]
for uid,c in a["cases"].items():
    texts=list(leaves(a["archive"]["wires"][uid]["messages"]))
    # Native advice includes an escaped inline JSON array in a tagged section.
    for s in list(texts):
        if "<Personas>" in s and "<Question>" in s:
            texts.extend(leaves(s.split("<Personas>")[-1].split("<Question>")[0].strip()))
    num=sum(any(r in s for s in texts) for r in c["restrictions"])
    rows.append(dict(count=len(c["restrictions"]),verbatim=num))
if __name__=="__main__":
    print(json.dumps(rows,indent=2))
