"""Audit square-bracket fields in actual development letters and visible writer facts."""
from collections import Counter,defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"compiled_letter_brevity_delegation_v1"))
with redirect_stdout(StringIO()):
    ctx=run_path(str(base/"compiled_letter_brevity_delegation_v1/replay.py"))
    archive=run_path(str(base/"compiled_letter_temperature_one_v1/observable_delivery.py"))
read,root=ctx["read"],ctx["root"]
fourth=root/"letter_fact_retry_fresh_v1/private"
fresh={r["uid"]:r for r in read(fourth/"SETTLED.json")["rows"] if r["method"]=="first"}
wire_hash=dict(read(fourth/"FROZEN.json")["wires"])
pattern=re.compile(r"\[([^\[\]\n]{1,100})\](?!\()")
tasks=defaultdict(set)
counts=defaultdict(Counter)
fields=Counter()
eligible={}
for u in sorted(ctx["roster"]):
    c=ctx["cards"][u]
    assert c["partition"]=="development"
    compiled=u in ctx["compiled"] and u not in ctx["changed"]
    arm="hybrid" if compiled else "gate"
    wire=dict(ctx["compiled"][u] if compiled else ctx["panel"]["base"][u]["actor_request"],temperature=1.0)
    assert ctx["panel"]["digest"](wire)==wire_hash[u]
    facts=([f for f in c["task"]["facts"] if f in wire["messages"][0]["content"].splitlines()] if compiled
           else json.loads(wire["messages"][-1]["content"])["fixed_facts"])
    for j in range(4):
        text=archive["answers"].get((u,j,arm)) if j<3 else fresh[u].get("answer")
        grade=ctx["scores"][u,j,arm] if j<3 else ctx["panel"]["measures"](fresh[u]["score"])
        if not text:
            continue
        slots=pattern.findall(text)
        key="brackets" if slots else "no_brackets"
        tasks[key].add(u)
        counts[key]["available"]+=1
        if grade:
            counts[key].update(graded=1,full=grade["completeness"]==5,joint=grade["joint"])
        if slots:
            fields.update(slots)
            eligible[u,j]=(wire,text)
            if "--inspect" in sys.argv:
                print(c["task"]["query"].splitlines()[0], j, slots, file=sys.stderr)
                if "--facts" in sys.argv: print(facts,file=sys.stderr)
assert sum(v["available"] for v in counts.values())==119
print(json.dumps(dict(groups={k:dict(v,letters=len(tasks[k])) for k,v in counts.items()},
    bracket_spans=sum(fields.values()),distinct_literal_fields=len(fields)),indent=2))
