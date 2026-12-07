"""Freeze choices from actual terminal text before attaching saved native scores."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json
import sys

from consensus import select

here=Path(__file__).resolve().parent
audit=run_path(str(here/"audit.py"))
ctx=audit["ctx"]
read,root=ctx["read"],ctx["root"]
panel=ctx["panel"]
digest=panel["digest"]
roster=ctx["roster"]
gate_roster=(roster-panel["compiled"])|ctx["changed"]
texts={}
for j in range(3):
    data=read(root/"compiled_letter_temperature_one_v1"/f"draw-{j}/private/SETTLED.json")
    for row in data["rows"]:
        u=row["uid"]
        if u in roster-gate_roster and row["actor_status"]=="OK":
            assert row["actor_request_sha256"]==digest(dict(ctx["compiled"][u],temperature=1.0))
            texts[u,j]=row["answer"]
for wave in (root/"benchpres_repeat_matched_v1").glob("wave-*"):
    expected={(x["unit"]["root_id"],x["unit"]["replicate"]):x["request"]
        for x in read(wave/"ACTOR_MANIFEST.json")["units"] if x["unit"]["method"]==panel["gate_name"]}
    for f in (wave/"generation/execution/visible").glob("*/record.json"):
        row=read(f)
        unit=row["unit"]
        u,j=unit["root_id"],unit["replicate"]
        if unit["method"]!=panel["gate_name"] or u not in gate_roster or row["status"]!="OK":
            continue
        wire=read(f.with_name("request.json"))
        assert wire==expected[u,j] and digest(wire)==row["request_sha256"] and (u,j) not in texts
        texts[u,j]=read(f.with_name("response.json"))["answer"]
choices={}
for u in roster:
    draws=[j for j in range(3) if (u,j) in texts]
    if draws:
        choices[u]={"medoid":draws[select([texts[u,j] for j in draws])],"earliest":draws[0],
            "shortest":min(draws,key=lambda j:len(texts[u,j].split()))}
totals=defaultdict(Counter)
profiles=defaultdict(Counter)
availability=Counter()
bounds=[0,0]
changes=Counter()
for u in sorted(roster):
    arm="gate" if u in ctx["changed"] else "hybrid"
    ss=[ctx["scores"][u,j,arm] for j in range(3)]
    assert all(s is None or (u,j) in texts for j,s in enumerate(ss))
    availability["texts"]+=sum((u,j) in texts for j in range(3))
    availability["scores"]+=sum(s is not None for s in ss)
    if u not in choices:
        availability["all_writer_failure"]+=1
        continue
    route=choices[u]
    x,y=(ss[route[k]] for k in ("medoid","earliest"))
    if route["medoid"]!=route["earliest"]:
        bounds[0]+=(x["joint"] if x else 0)-(y["joint"] if y else 1)
        bounds[1]+=(x["joint"] if x else 1)-(y["joint"] if y else 0)
    if any(s is None for s in ss):
        continue
    availability["complete_letters"]+=1
    prof=ctx["cases"][u]["analysis_group_id"]
    for k in ("joint","aar","aar_den","mr","mr_den","completeness","complete_den"):
        for name,j in route.items():
            totals[name][k]+=ss[j][k]
        totals["uniform_x3"][k]+=sum(s[k] for s in ss)
    totals["joint_oracle"]["joint"]+=max(s["joint"] for s in ss)
    profiles[prof]["net_vs_uniform_x3"]+=3*x["joint"]-sum(s["joint"] for s in ss)
    changes["index_changed"]+=route["medoid"]!=route["earliest"]
    changes["pass_gained"]+=x["joint"]>y["joint"]
    changes["pass_lost"]+=x["joint"]<y["joint"]
output=dict(availability=availability,totals=totals,
    complete_profile_joint_deltas_vs_uniform_x3=sorted(v["net_vs_uniform_x3"] for v in profiles.values()),
    changes=changes,all_assigned_joint_delta_vs_earliest=bounds)
print(json.dumps(output,indent=2))
