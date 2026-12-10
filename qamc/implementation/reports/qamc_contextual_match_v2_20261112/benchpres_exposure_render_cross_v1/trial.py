"""Cross fixed source exposure with a deterministic emphasis transformation."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE/"final_admission_ablation_v1"))
from matched import Matched, read, pin, sha
fresh=run_path(str(BASE/"benchpres_fresh_external_extension_v1/trial.py"))
from entry import compiled_request, adapt, writer_path, route, MARKER
from serve_compiled_letter import GUIDANCE
from entry_render import complete
root=fresh["RUNS"]
latest,latest_cases,protocol=fresh["enrollment"]()
plan=read(fresh["ORIGINAL"])
cases={c["uid"]:c for c in plan["cases"]}
assert len(cases)==48 and all(not c["independent_confirmation"] for c in cases.values())
old=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
full={}
for row in plan["generation"].values():
    u=row["unit"]
    if u["method"]=="PAPER_SELECTIVITY":
        wire=row["request"]
        uid=u["root_id"]
        assert full.setdefault(uid,wire)==wire
wires,subjects={},{}
for uid,case in cases.items():
    c=latest[uid] if uid in latest else old[uid]
    task,sources=c["task"],c["sources"]
    query=task["query"]
    msg,=full[uid]["messages"]
    suffix="\n\n"+query.replace(MARKER,GUIDANCE+MARKER,1)
    assert msg["content"].endswith(suffix)
    profile=msg["content"][:-len(suffix)]
    wire=compiled_request(task,sources,profile)
    if route(task)!="correspondence" or writer_path(wire,[s["text"] for s in sources])!="compiled":
        continue
    subjects[uid]=c
    for arm,raw in (("selected",wire),("full",full[uid])):
        wires[uid,arm]=adapt(query,dict(raw,temperature=1.0))
    a,b=(wires[uid,arm] for arm in ("selected","full"))
    assert {k:v for k,v in a.items() if k!="messages"}=={k:v for k,v in b.items() if k!="messages"}
    selected=a["messages"][0]["content"]
    original=b["messages"][0]["content"]
    drop={s["text"] for s in sources if s["text"] not in selected.splitlines()}
    assert selected=="".join(line for line in original.splitlines(keepends=True) if line.rstrip("\r\n") not in drop)
    assert selected.endswith(suffix)
cohorts="""compiled_letter_temperature_one_v1 benchpres_fresh_external_extension_v1 selectivity_withdrawal_v1
benchpres_compiled_render_v1 selectivity_three_expression_v1 structured_letter_layout_v1 benchpres_repeat_matched_v1
benchpres_matched_paper_v1 benchpres_first_draw_reconciliation_v1 compiled_letter_emphasis_v1
benchpres_final_three_draw_v1""".split()
engine=Matched(root,HERE.name,cases,cohorts,dict(arms=["full","selected"],eligible=sorted(subjects),requests=sorted([*k,sha(w)] for k,w in wires.items()),draw="earliest exact service match per exposed task and request",grader="native Qwen"))
print(f"compiled: {len(subjects)}/48 letters",flush=True)
answers=engine.stage("Writer",wires)
rows=[]
changed=Counter()
for (uid,arm),r in sorted(answers.items()):
    c=subjects[uid]
    before=r["answer"]
    after=complete(c["task"],c["sources"],wires[uid,arm],before) if before is not None else None
    changed[arm]+=before!=after
    for suffix,ans in (("off",before),("on",after)):
        rows.append(dict(uid=uid,method=arm+"_"+suffix, actor_status=r["status"],answer=ans,score=None))
def grade(jobs):
    simplified={(u,a+"/"+f):w for (u,a,f),w in jobs.items()}
    result=engine.stage("BenchAttrs",simplified)
    return {k:result[k[0],k[1]+"/"+k[2]] for k in jobs}
fresh["TRANSFER"].grade("BenchPreS",rows,cases,protocol,grade)
pin(engine.private/"ROWS.json",rows)
by_uid=defaultdict(dict)
for row in rows:
    by_uid[row["uid"]][row["method"]]=fresh["native"](row.get("score"))
totals=defaultdict(Counter)
pairs=defaultdict(Counter)
groups=defaultdict(list)
contrasts=[("selected_off","full_off"),("selected_on","selected_off"),("full_on","full_off"),("selected_on","full_on")]
usable=0
for uid,arms in sorted(by_uid.items()):
    if not all(arms.values()):
        continue
    usable+=1
    for arm,values in arms.items():
        totals[arm].update(values)
    for left,right in contrasts:
        diff=arms[left]["joint"]-arms[right]["joint"]
        pairs[left+" minus "+right]["win" if diff>0 else "loss" if diff<0 else "tie"]+=1
    interaction=arms["selected_on"]["joint"]-arms["selected_off"]["joint"]-arms["full_on"]["joint"]+arms["full_off"]["joint"]
    groups[cases[uid]["analysis_group_id"]].append(interaction)
eligible=len(subjects)
diff=totals["selected_on"]["joint"]-totals["full_on"]["joint"]
res=dict(assigned=48,eligible=eligible,eligible_profiles=len({cases[u]["analysis_group_id"] for u in subjects}),common=usable,changed=changed,cells=totals,pairs=pairs,profile_interactions=sorted([len(v),sum(v)] for v in groups.values()),all_roster_joint_difference_bounds=[diff-(eligible-usable),diff+(eligible-usable)],cost=engine.stats)
pin(engine.private/"SUMMARY.json",res)
print(json.dumps(res,indent=2))
