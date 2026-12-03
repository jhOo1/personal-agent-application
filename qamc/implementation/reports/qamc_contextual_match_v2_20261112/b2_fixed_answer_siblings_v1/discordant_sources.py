"""Read-only matched-case index. --local additionally prints unredacted development evidence."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import re
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
if not os.getenv("QAMC_DISCORDANCE_RUN"):
    os.environ["QAMC_DISCORDANCE_RUN"]="1"
    shell=(HERE/"run.sh").read_text().replace('script="$1/compare.py"', 'script="$QAMC_DISCORDANCE_SCRIPT"')
    os.environ["QAMC_DISCORDANCE_SCRIPT"]=str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",shell,str(HERE/"run.sh"),*sys.argv[1:]])
os.environ["QAMC_SOFT_VISIBILITY"]="1"
with redirect_stdout(StringIO()) as output:
    run=run_path(str(HERE/"soft_visibility.py"))
assert json.loads(output.getvalue())==json.loads((HERE/"SOFT_VISIBILITY.json").read_bytes())
c=run["c"]
rows=[]
for uid in sorted(run["seen"]):
    if run["visibility"](uid)!="all_B":
        continue
    q,f=[run["exact"](uid,run[m]) for m in ("Q","F")]
    if q==f:
        continue
    card=run["cards"][uid]
    labels,=set(re.findall(r"<Intent>\s*([ABC]+)\s*</Intent>",card["score_frames"]["Figure14Judge"]["messages"][1]["content"]))
    stages=run["cache"][uid]["draws"]["1"]
    writer=c.old.REPO/stages["Writer"]
    packet=json.loads(c.READ(writer.with_name("request.json"))["messages"][1]["content"])
    visible={r["memory_id"] for r in packet["history"]}
    flags=Counter(x for s,x in zip(card["sources"],labels,strict=True) if s["memory_id"] in visible)
    row={"side":"Q_only" if q else "F_only","author_A":labels.count("A"),"author_B":labels.count("B"),
         "visible_A":flags["A"],"visible_B":flags["B"],
         "matches":{m:[run["marks"][uid,run[m],t][0] for t in c.TRACKS] for m in ("Q","F")}}
    rows.append(row)
    if "--local" in sys.argv:
        print(uid,card["task"]["query"],row,file=sys.stderr)
        for s,x in zip(card["sources"],labels,strict=True):
            if s["memory_id"] in visible:
                print(x,s["text"][:160],file=sys.stderr)
        for t in c.TRACKS:
            p=c.old.REPO/stages["grade/"+t+"/"+t]
            print(t,c.READ(p.with_name("response.json"))["answer"][-1200:],file=sys.stderr)
        for m in ("Q","F"):
            print(m,run["answers"][uid,run[m]][:850],file=sys.stderr)
assert len(rows)==6
print(json.dumps(rows,indent=2))
