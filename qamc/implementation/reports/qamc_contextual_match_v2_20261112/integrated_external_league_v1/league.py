"""Match five existing systems on both grading templates and the same assignments."""
import json
import sys
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path

here=Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    ctx=run_path(str(here.parent/"empty_writer_residuals_v1/rollup.py"))
narrow=ctx["narrow"]
rescue=ctx["rescue"]
root=rescue["p"]["ROOT"]
read=rescue["p"]["read"]
study=root/"figure17_memgate_wide_v1/private"
cards=narrow["cards"]
wide={r["uid"]:r for r in read(root/"qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"] if r["uid"] in cards}
frames=read(study/"FROZEN.json")["cards"]
practice={u:r["PRACTICE"] for u,r in zip(ctx["prepared"]["queries"],ctx["grades"],strict=True)}
qwen=read(root/"qwen_fixed_judge_wide_v1/private/FROZEN.json")
wires={(u,t,a) for u,t,a,ans,old,w in qwen["wires"] if u in cards and w["model"]=="qwen3.8-flash" and rescue["p"]["sha"](dict(w,model="gpt-4.1"))==old}
assert qwen["origin"]==rescue["p"]["sha"](read(study/"FROZEN.json"))
paired_rows = {}
tables=defaultdict(Counter)
missing=Counter()
by_group=defaultdict(lambda:defaultdict(Counter))
for u,c in cards.items():
    if c["domain"]!="RPEval":
        continue
    assert rescue["cards"][u]["partition"]=="development"
    if u not in wide:
        missing["no_wide_assignment"]+=1
        continue
    assert c["positions"]==wide[u]["positions"] and c["group"]==wide[u]["group"]
    assert all(frames[u]["frames"][t]==c["score_frames"][t] for t in ("DetailedJudge","Figure14Judge"))
    f=narrow["families"][json.dumps(c["task"],sort_keys=True)]
    h=narrow["histories"][json.dumps([c["task"],c["sources"]],sort_keys=True)]
    s=narrow["indexed"][f,h]["scores"]
    incumbent=s["old"]
    if narrow["new"][u]!=narrow["old"][u]:
        incumbent=narrow["fresh"][u]["narrow"]
    if u in rescue["choices"]:
        incumbent=rescue["rows"][u]["restore"]
    arms=dict(integrated=practice.get(u,incumbent),rp=s["rp"],memadapter=s["memadapter"])
    for arm,name in (("NATIVE","ipec_fig17"),("MEMGATE","memgate_fig17")):
        grades=wide[u]["arms"][arm]["scores"]
        arms[name]=[]
        for t in ("DetailedJudge","Figure14Judge"):
            g=grades.get(t) or {}
            v=g.get("match",{}) if t=="DetailedJudge" else g
            if g.get("status")=="OK" and v.get("matched") is not None:
                assert (u,t,arm) in wires and v["positions"]==c["positions"]
            arms[name].append(v.get("matched") if g.get("status")=="OK" else None)
    if any(None in values for values in arms.values()):
        missing["incomplete_grade"]+=1
        continue
    paired_rows[u] = arms
    for section in ("all",c["stratum"]):
        out=tables[section]
        out.update(tasks=1,positions=c["positions"])
        for arm,pair in arms.items():
            for t,v in zip(("detailed","fig14"),pair,strict=True):
                assert 0<=v<=c["positions"]
                out[t+"_"+arm]+=v
                by_group[section][arm,t][c["group"]]+=arms["integrated"][0 if t=="detailed" else 1]-v
assert tables["all"]["tasks"]+sum(missing.values())==151
checks = {}
for section, methods in by_group.items():
    checks[section] = {}
    for (arm,t),g in methods.items():
        if arm == "integrated":
            continue
        checks[section][arm+"_"+t] = dict(groups=len(g),wins=sum(v>0 for v in g.values()),
            ties=sum(v==0 for v in g.values()),losses=sum(v<0 for v in g.values()),
            remove_one_group_gain=[sum(g.values())-max(g.values()),sum(g.values())-min(g.values())])
print(json.dumps(dict(common=tables,missing=missing,group_sensitivity=checks),indent=2))
