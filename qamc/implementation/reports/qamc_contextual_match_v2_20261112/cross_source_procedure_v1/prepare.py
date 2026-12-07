from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys
import subprocess
from collections import Counter

here=Path(__file__).resolve().parent
policy=run_path(str(here/"policy.py"))["adapt"]
with redirect_stdout(StringIO()):
    ctx=run_path(str(here.parent/"integrated_preference_gaps_v1/exposure.py"))
root=ctx["p"]["ROOT"]
read,sha=ctx["p"]["read"],ctx["p"]["sha"]
cards=ctx["schedule"]
donors=json.loads(subprocess.check_output([sys.executable,str(here/"inventory.py"),sys.argv[1],"donors"]))
groups={cards[u]["group"] for u in donors}
queries={cards[u]["task"]["query"] for u in donors}
sources={s["text"] for u in donors for s in cards[u]["sources"]}
enrolled=set()
screen=Counter()
for uid,c in cards.items():
    if c["domain"]!="RPEval":
        continue
    q=c["task"]["query"]
    dummy={"messages":[{"content":""}]}
    if uid not in ctx["empty_ids"]:
        status="nonempty"
    elif policy(q,dummy)==dummy:
        status="no_procedure"
    elif c["group"] in groups or q in queries:
        status="discovery_group_or_query"
    elif any(s["text"] in sources for s in c["sources"]):
        status="shared_source_text"
    else:
        enrolled.add(uid)
        status="enrolled"
    screen[status]+=1
assert sum(screen.values())==151
ordered=iter(cards)
jobs,links,rows={},{},{}
def capture(task,sources,request):
    uid=next(ordered)
    assert task==cards[uid]["task"] and sources==cards[uid]["sources"]
    def observe(stage,wire):
        if uid in enrolled and stage in ("Actor","Writer"):
            base=ctx["adapt"](task["query"],wire)
            assert sha(base)==ctx["practice"].get(uid,ctx["setup"]["terminal"][uid][1])
            n=ctx["narrow"]
            card=cards[uid]
            family=n["families"][json.dumps(task,sort_keys=True)]
            history=n["histories"][json.dumps([task,sources],sort_keys=True)]
            score=ctx["practice_scores"].get(uid,n["indexed"][family,history]["scores"]["old"])
            rows[uid]=dict(positions=card["positions"],stratum=card["stratum"],group=card["group"],
                           archive=score)
            for arm,w in (("CURRENT",base),("TRANSFER",policy(task["query"],base))):
                h=sha(w)
                jobs[h,arm]=w
                links[uid,arm]=h
        return request(stage,wire)
    return ctx["policy"](task,sources,observe)
with redirect_stdout(StringIO()):
    ctx["p"]["measure"](capture)
assert set(rows)==enrolled

print(json.dumps(dict(jobs=[[h,a,w] for (h,a),w in jobs.items()], links=[[u,a,h] for (u,a),h in links.items()],rows=rows,screen=screen, donors=len(donors),donor_groups=len(groups),donor_queries=len(queries)),ensure_ascii=False))
