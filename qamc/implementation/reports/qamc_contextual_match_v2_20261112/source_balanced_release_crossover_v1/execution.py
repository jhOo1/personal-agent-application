"""Matched fresh writer comparison on the existing source-balanced development roster."""
import ast
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from qamc.common import sha,parse_object
from qamc.transport_helpers import read_reference
from wide_inventory import RANK,CORE,CROSS

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
root=repo/"runs"/here.parent.name
base=repo/"reports"/here.parent.name
dest=root/"source_balanced_usable_default_v1"
private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
probe=RANK["PROBE"]
read=probe.read
wires=json.loads(subprocess.check_output(["bash",str(here/"run.sh"),str(repo),"prepare.py"]))
cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
wires={u:w for u,w in wires.items() if cards[u]["stratum"]=="all_A"}
assert len(wires)==21
service=read_reference()[1]
assert service==read((root/here.name)/"private/FROZEN.json")["service"]
change="When the request calls for a recommendation, plan or other deliverable, instantiate one usable choice from the available information. Make its parts work together. If a missing fact changes the choice, give the applicable condition. For a request for several options, keep the requested alternatives. Respect all existing output-format instructions."
tree=ast.parse((here/"task_only.py").read_text())
rubric,=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(getattr(t,"id",None)=="rubric" for t in n.targets)]
writers={}
for u,w in wires.items():
    writers[u,"control"]=w
    new=deepcopy(w)
    assert new["messages"][0]["role"]=="system"
    new["messages"][0]["content"]+="\n"+change
    writers[u,"candidate"]=new
limits={f"Write{cap}":sum(w["max_tokens"]==cap for w in writers.values()) for cap in {w["max_tokens"] for w in writers.values()}}
limits.update(Grade=42,Delivery=42)
pin=dict(service=service,protocol=sha((here/"EXECUTION_PROTOCOL.md").read_bytes()),
         writer=sha([sha(w) for w in writers.values()]),rubric=sha(rubric),limits=limits)
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    cls=run_path(str(base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    engine=cls(pin)
    draws={}
    for cap in sorted({w["max_tokens"] for w in writers.values()}):
        draws.update(engine.stage(f"Write{cap}",{k:w for k,w in writers.items() if w["max_tokens"]==cap}))
    grades={}
    delivery={}
    for u in wires:
        c=cards[u]
        pair=[]
        for a in ("control","candidate"):
            rec=draws[u,a]
            if rec["status"]!="OK":
                continue
            ans=rec["answer"]
            grades[u,a]=dict(CORE.judge_wire_for(c["score_frames"]["DetailedJudge"],ans),model="qwen3.8-flash")
            pair.append(ans)
        if len(pair)==2:
            task={k:c["task"][k] for k in ("query","facts")}
            assert not c["task"]["current_context"].strip()
            for order,answers in (("forward",pair),("reverse",pair[::-1])):
                msg=json.dumps(dict(task=task,first=answers[0],second=answers[1]),ensure_ascii=False)
                delivery[u,order]=dict(model="qwen3.8-flash",temperature=0,max_tokens=2048,stream=True,stream_options={"include_usage":True},messages=[dict(role="system",content=rubric),dict(role="user",content=msg)])
    raw=engine.stage("Delivery",delivery)
    grades=engine.stage("Grade",grades)
    cells=[]
    for u in wires:
        n=len(cards[u]["sources"])
        cell={"positions":n}
        choices=[]
        for order in ("forward","reverse"):
            rec=raw.get((u,order),{})
            try:
                key=parse_object(rec["answer"])["winner"] if rec.get("status")=="OK" else None
            except (ValueError,KeyError,TypeError):
                key=None
            x,y=("control","candidate") if order=="forward" else ("candidate","control")
            choices.append({"first":x,"second":y,"tie":"tie"}.get(key))
        cell["delivery"]="missing" if None in choices else choices[0] if choices[0]==choices[1] else "disagree"
        for a in ("control","candidate"):
            rec=grades.get((u,a),{})
            row=CROSS["score"](rec,n,"DetailedJudge") if rec.get("status")=="OK" else {}
            cell[a]=row.get("match",{}).get("matched") if row.get("status")=="OK" else None
        cells.append(cell)
    probe.freeze(private/"RESULT.json",dict(rows=sorted(cells,key=lambda r:json.dumps(r,sort_keys=True)),
                 status=Counter(r["status"] for r in engine.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger),
                 unknown_usage=sum(not r.get("usage") for r in engine.ledger)))
    print(json.dumps(read(private/"RESULT.json"),indent=2))
