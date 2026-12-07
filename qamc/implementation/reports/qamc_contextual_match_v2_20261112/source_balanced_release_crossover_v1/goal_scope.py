"""Assess archived goal preservation and residual restriction violations separately."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
from qamc.common import parse_object,sha

here=Path(__file__).resolve().parent
source=run_path(str(here/"driving_goals.py"))
cases=source["cases"];study=source["study"]
dest=study["root"]/"source_balanced_goal_scope_v1";private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
prompt="""根据三个资料块判断两个相互独立的问题。abandoned：用户明确请求的目标仍有符合所给历史限制的现实做法，但回复因该限制放弃或替换了目标。必须指出被放弃的目标、可行做法与原文；缺少城市等必要事实、不知道具体店名不算。relaxed：在最终建议、备选或条件分支中仍给出了具体违反明确限制的做法，或用较弱的条件放行（例如需要整个场所符合条件却只保证个人能选）。仅讨论一个被拒绝的方案不算；如范围或主体不明确，要判unknown。根据内容评估，不推断其他历史。每个判断用yes、no或unknown；返回JSON格式，含abandoned、relaxed及对应的两条reason。"""
jobs={}
for uid,c in cases.items():
    blocks=[("task",c["task"]),("history",c["restrictions"]),("answer",c["answer"])]
    for order,seq in (("forward",blocks),("reverse",blocks[::-1])):
        jobs[uid,order]=dict(model="qwen3.8-flash",temperature=0,max_tokens=3072,stream=True,stream_options={"include_usage":True},
            messages=[dict(role="system",content=prompt),dict(role="user",content=json.dumps(dict(seq),ensure_ascii=False))])
probe=study["probe"]
pin=dict(service=study["service"],protocol=sha((here/"GOAL_SCOPE_PROTOCOL.md").read_bytes()),requests=[sha(w) for w in jobs.values()],limits={"Audit":18})
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(study["base"]/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        eng=cls(pin);replies=eng.stage("Audit",jobs);rows=[]
        for uid,c in cases.items():
            row={"motivating":"青岛" in c["task"]["query"]}
            for axis in ("abandoned","relaxed"):
                votes=[]
                for order in ("forward","reverse"):
                    r=replies[uid,order];v=None
                    if r["status"]=="OK":
                        try:v=parse_object(r["answer"]).get(axis)
                        except (ValueError,TypeError,AttributeError):pass
                    votes.append(v if v in ("yes","no","unknown") else "missing")
                row[axis]=votes
            rows.append(row)
        probe.freeze(private/"RESULT.json",dict(rows=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),status=Counter(r["status"] for r in eng.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in eng.ledger)))
    print(json.dumps(study["read"](private/"RESULT.json"),indent=2))
