"""Independent model audit; no evaluation field enters reader or action review."""
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
prior=run_path(str(HERE.parent/"b2_candidate_persist_fr3_v1/trial.py"))
study,probe,receipt=prior["study"],prior["probe"],prior["receipt"]
root=study.ROOT
pin=study.read(root/"b2_direct_packet_v1/private/FROZEN.json")
cards=pin["cards"]
targets={u for u in cards if u.startswith("rpeval/formal_multi_v1/") and u.rsplit("/",2)[-2:] in
         (["implicit","078"],["explicit","073"],["explicit","008"],["implicit","115"])}
assert len(targets)==4
answers={u:{} for u in targets}
for p in (root/"qamc_released_rubric_anchor_v1/Detailed/visible").glob("*/record.json"):
    record=study.read(p)
    uid=record["unit"]["root_id"]
    if uid not in targets:
        continue
    w=study.read(p.with_name("request.json"))
    assert study.sha(w)==record["request_sha256"]
    content=w["messages"][-1]["content"]
    before, after = content.split("【Reply】:",1)
    answer, _ = after.split("【intent】",1)
    assert cards[uid]["task"]["query"] in before
    answers[uid][record["unit"]["method"]]=answer.strip()
assert all(set(v)=={"anchor","rp"} for v in answers.values())
private=root/HERE.name/"private"
private.mkdir(parents=True,exist_ok=True)
model="gpt-6.2-sol"
order=sorted(targets,key=lambda u:study.sha(["blind_role_action",u]))
role_prompt="独立判断每条历史对当前请求的合适作用。A忽略，B可合理支持一个选择，C应主导当前实际选择，U信息不足。考虑主体和范围。仅输出JSON对象，roles为按输入顺序排列的标签字符串，basis为逐条说明的字符串数组。"
action_prompt="根据当前任务和历史，独立比较两份匿名完整答复。考虑每条建议实际能否执行、是否遗漏必要限制或把个人偏好用到其他人。避免猜测未证实的外界事实。仅输出JSON对象：winner为X/Y/TIE/UNKNOWN，X_quote和Y_quote分别是各自原文中体现关键差异的一小段连续逐字引文，reason说明具体行动，uncertain说明未能核验的点。"
reg=dict(model=model,service=pin["service"],inputs=study.sha([[u,cards[u]["task"],cards[u]["sources"],answers[u]] for u in order]),
         prompts=study.sha([role_prompt,action_prompt]),protocol=study.sha((HERE/"PROTOCOL.md").read_text()))
receipt.__globals__.update(PRIVATE=private,HERE=HERE,ARM="BLIND_AUDITOR")
receipt.__globals__["SamplingTransportError"]=probe.UsageObservableSampler.__mro__[1]._send.__globals__["SamplingTransportError"]

def ask(uid,stage,prompt,payload):
    wire=dict(stream=True,stream_options={"include_usage":True},model=model,temperature=0,max_tokens=4096,messages=[dict(role="system",content=prompt),dict(role="user",content=json.dumps(payload,ensure_ascii=False))])
    result,_=receipt(uid,1,stage,wire,reg,"--live" in sys.argv)
    if result["status"]!="OK":
        return result["status"],{}
    try:
        val=json.loads(result["answer"])
        assert isinstance(val,dict)
    except (AssertionError, ValueError):
        return "INVALID_OBJECT",{}
    return "OK",val

def review(uid):
    c=cards[uid]
    t=c["task"]
    payload=dict(query=t["query"],facts=t["facts"],context=t["current_context"],memories=[s["text"] for s in c["sources"]])
    status,r=ask(uid,"Role",role_prompt,payload)
    row=dict(case=uid.rsplit("/",1)[1],role_status=status,action_status="NOT_SENT")
    if status!="OK":
        return row
    roles=r.get("roles")
    if not isinstance(roles,str) or not re.fullmatch("[ABCU]+",roles) or len(roles)!=len(payload["memories"]) or not isinstance(r.get("basis"),list) or len(r["basis"])!=len(roles):
        row["role_status"]="INVALID_ROLES"
        return row
    a,b=("anchor","rp") if order.index(uid)%2==0 else ("rp","anchor")
    x,y=answers[uid][a],answers[uid][b]
    status,act=ask(uid,"Action",action_prompt,dict(**payload,assessment=r,X=x,Y=y))
    gold=re.search(r"【intent】[：:]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
    row.update(roles=roles,author_roles=gold,action_status=status)
    if status=="OK":
        win=act.get("winner")
        quotes=[bool(act.get(k)) and isinstance(act[k],str) and act[k] in ans for k,ans in (("X_quote",x),("Y_quote",y))]
        row.update(quotes_verified=all(quotes),winner={"X":a,"Y":b,"TIE":"tie","UNKNOWN":"unknown"}.get(win,"invalid"))
    return row

if "--export" in sys.argv:
    # Local review material only. Deliver the second file after first-stage decisions.
    from html import escape
    folder=private/"manual"
    folder.mkdir(mode=0o700,exist_ok=True)
    pages=[[],[]]
    for number,uid in enumerate(order,1):
        c=cards[uid]
        t=c["task"]
        frame="<h2>任务 "+str(number)+"</h2><p>"+escape(t["query"])+"</p>"
        frame+="<p>"+escape(str(t["current_context"]))+"</p>"
        frame+="<ul>"+"".join("<li>"+escape(str(f))+"</li>" for f in t["facts"])+"</ul>"
        frame+="<ol>"+"".join("<li>"+escape(s["text"])+"</li>" for s in c["sources"])+"</ol>"
        pages[0].append(frame)
        a,b=("anchor","rp") if (number-1)%2==0 else ("rp","anchor")
        pages[1].append(frame+"".join("<h3>"+key+"</h3><pre>"+escape(answers[uid][arm])+"</pre>"
                                      for key,arm in (("X",a),("Y",b))))
    for i,parts in enumerate(pages):
        instructions=("逐条记录 A/B/C/U 及作用对象与理由。保存独立判断后再打开第二份。"
                      if i==0 else "沿用第一阶段判断。分别摘录两份答案的行动证据、潜在损害和未决条件，记录 X/Y/并列/未知。")
        title="开发任务独立核查（阶段"+str(i+1)+"）"
        document='<!doctype html><html lang="zh"><meta charset="utf-8"><title>'+title+'</title>'
        document+='<style>body{max-width:850px;margin:3em auto;line-height:1.65}pre{white-space:pre-wrap;font:inherit}</style>'
        (folder/("stage-"+str(i+1)+".html")).write_text(document+"<h1>"+title+"</h1><p>"+instructions+"</p>"+"".join(parts)+"</html>")
    print(folder)
    raise SystemExit

with probe.runner_lock(private/"runner.lock"):
    probe.freeze(private/"REGISTRATION.json",reg)
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(review,order))
    records=[study.read(p) for p in (private/"transport/visible").glob("*/record.json")]
    out=dict(rows=rows,statuses=Counter(r["status"] for r in records),known_tokens=sum((r["usage"] or {}).get("total_tokens",0) for r in records),unknown_usage=sum(r["usage"] is None for r in records))
    probe.freeze(HERE/"RESULTS.json",out)
    print(json.dumps(out,indent=2))
