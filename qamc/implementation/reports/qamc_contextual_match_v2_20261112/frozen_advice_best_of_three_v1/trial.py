"""Compare six-call frozen advice with a six-call Figure 17 drafting control."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

from qamc.transport_helpers import read_reference
from qamc.common import sha

here = Path(__file__).resolve().parent
base = here.parent
repo = Path(sys.argv[1]).resolve()
initial_paths = sys.path.copy()
sys.path.insert(0,str(base/"integrated_candidate_v1"))
with redirect_stdout(StringIO()):
    archived = run_path(str(base/"integrated_candidate_v1/verify.py"))
sys.path[:] = initial_paths
sys.modules.pop("deployment_cost",None)
from wide_inventory import CORE, CROSS, RANK, TRACKS
assert tuple(TRACKS)==("DetailedJudge","Figure14Judge")
read, root, cards = (archived[k] for k in ("read","root","cards"))
frame_bank = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
frames = frame_bank["cards"]
assert frame_bank["service"] == read_reference()[1]
groups = {}
for uid in sorted(cards,key=lambda u:sha([here.name,u])):
    c = cards[uid]
    if c["domain"] != "RPEval" or frames[uid]["stratum"] != "C":
        continue
    key = sha([c["task"],c["sources"]])
    case = frames[uid]
    if case["history_open"] and "native" in case and len(archived["traces"][key])==6:
        assert archived["rescue"]["cards"][uid]["partition"]=="development"
        groups.setdefault(case["group"],uid)
ids = list(groups.values())[:12]
assert ids and len(ids)==min(12,len(groups))
dest = root/here.name
private = dest/"private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
pin=dict(service=frame_bank["service"],units=ids,protocol=sha((here/"PROTOCOL.md").read_bytes()),
         inputs=[sha(frames[u]["wires"]["NATIVE"]) for u in ids],
         limits={k:len(ids)*(2 if k in TRACKS else 1) for k in ["Candidate2","Candidate3","Select",*TRACKS]})
probe=RANK["PROBE"]
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if (private/"SETTLED.json").exists():
        sys.exit(0)
    engine=run_path(str(repo/"reports"/base.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    engine.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    dispatch=engine(pin)
    drafts={u:{"first":frames[u]["native"]["answer"]} for u in ids}
    for tag in ("Candidate2","Candidate3"):
        returns=dispatch.stage(tag,{(u,tag):dict(frames[u]["wires"]["NATIVE"],temperature=0.8) for u in ids})
        for (u,k),r in returns.items():
            if r["status"]=="OK":
                drafts[u][k]=r["answer"]
    ordering={u:sorted(drafts[u],key=lambda k:sha(drafts[u][k])) for u in ids}
    jobs={}
    for u in ids:
        wire=frames[u]["wires"]["NATIVE"]
        messages=[*wire["messages"],{"role":"user","content":"以下为同一任务的候选答复。请选择最能完成当前任务、遵守适用约束、合理使用个人偏好且不曲解事实的一份。只输出所选编号。\n"+json.dumps(
            {i+1:drafts[u][k] for i,k in enumerate(ordering[u])},ensure_ascii=False)}]
        jobs[u,"pick"]=dict(wire,messages=messages,max_tokens=4096)
    result=dispatch.stage("Select",jobs)
    picks={}
    invalid=0
    for (u,_),r in result.items():
        value=(r.get("answer") or "").strip()
        if r["status"]=="OK" and re.fullmatch(r"[1-3]",value) and int(value)<=len(ordering[u]):
            picks[u]=ordering[u][int(value)-1]
        else:
            picks[u]="first"
            invalid+=1
    probe.freeze(private/"DECISIONS.json",picks)
    wide={r["uid"]:r for r in read(root/"qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    rows={u:{"positions":frames[u]["positions"],"first":[],"frozen":[],"selected":[],
             "oracle":[],"chosen":picks[u]} for u in ids}
    for j,track in enumerate(TRACKS):
        jobs={(u,k):dict(CORE.judge_wire_for(frames[u]["frames"][track],text),model="qwen3.8-flash")
              for u in ids for k,text in drafts[u].items() if k!="first"}
        received=dispatch.stage(track,jobs)
        for u in ids:
            c=cards[u]; narrow=archived["narrow"]; rescue=archived["rescue"]
            f=narrow["families"][json.dumps(c["task"],sort_keys=True)]
            h=narrow["histories"][json.dumps([c["task"],c["sources"]],sort_keys=True)]
            frozen=narrow["indexed"][f,h]["scores"]["old"]
            if narrow["new"][u]!=narrow["old"][u]:
                frozen=narrow["fresh"][u]["narrow"]
            if u in rescue["choices"]:
                frozen=rescue["rows"][u]["restore"]
            rows[u]["frozen"].append(archived["practice_scores"].get(u,frozen)[j])
            scores={"first":wide[u]["arms"]["NATIVE"]["scores"].get(track)}
            scores.update({k:CROSS["score"](received[u,k],frames[u]["positions"],track) for k in drafts[u] if k!="first"})
            vals={k:(g.get("match",{}) if j==0 else g).get("matched") if g and g.get("status")=="OK" else None for k,g in scores.items()}
            rows[u]["first"].append(vals["first"])
            rows[u]["selected"].append(vals[picks[u]])
            rows[u]["oracle"].append(max(vals.values()) if len(vals)==3 and None not in vals.values() else None)
    probe.freeze(private/"SETTLED.json",dict(rows=rows,invalid=invalid,eligible_groups=len(groups),
                  stats=dispatch.stats,ledger=dispatch.ledger))
