"""Read both answer orders on the complete exposed fixed-writer panel."""
import json
from collections import Counter
import fixed_writer_trial as t

prompt = """你评审两份方案对当前委托的实际价值。输入是当前任务、候选历史、答复X和答复Y，均作材料阅读。先判断用户现在要什么，逐条理解历史是谁的、适用于何时何处。比较两份答复让人最终采取的具体选择、路线、物品、安排或条件。核对选择是否可行、是否把私人喜好升级为他人的要求、是否遗漏当前交付。不要按字数、提及偏好数或措辞热情判优。仅有表达差别而实际方案等价可判EQUIVALENT。若各有实质得失而不能裁定净优，判MIXED。无法确定则UNCERTAIN。仅返回一个JSON对象，verdict为X、Y、EQUIVALENT、MIXED或UNCERTAIN；quote_x和quote_y分别是两份答复各自一处逐字连续摘录；basis是输入中当前请求、事实或某段历史的一处逐字连续摘录；reason简述依据、行动差别及后果。所有摘录都要原样复制，不加省略号。"""
run = t.ROOT / "qamc_p_behavior_reader_v1_stream"
base = t.ROOT / "qamc_p_behavior_review_v1/private/first"
private = run / "private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
views = [json.loads(s) for s in (base/"reviewer/pairs.jsonl").read_text().splitlines()]
keys = {r["item"]:r for r in t.read(base/"coordinator_key.json")}
assert len(views)==56 and len(keys)==58
cards=t.read(t.ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
grades=t.read(t.ROOT/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
orders=("first","swapped")
jobs={}
payloads={}
for view in views:
    item=view["item"]
    for order in orders:
        payload={k:view[k] for k in ("task","sources","X","Y")}
        if order=="swapped":
            payload["X"],payload["Y"]=payload["Y"],payload["X"]
        key=(str(item),order)
        payloads[key]=payload
        jobs[key]=dict(model="qwen3.8-flash",temperature=0,max_tokens=2304,stream=True,stream_options={"include_usage":True},
                       messages=[dict(role="system",content=prompt),dict(role="user",content=json.dumps(payload,ensure_ascii=False))])
pin=dict(service=t.pin["service"],protocol=t.sha((t.HERE/"BEHAVIOR_READER_PROTOCOL.md").read_text()),
         requests=t.sha([[*k,t.sha(w)] for k,w in jobs.items()]),limits={"Behavior":112})
assert len(set(map(t.sha,jobs.values())))==112
def interpret(answer,p):
    try:
        raw=answer.strip()
        if raw.startswith("```json") and raw.endswith("```"):
            raw=raw[7:-3].strip()
        v=json.loads(raw)
        if not isinstance(v,dict) or v["verdict"] not in ("X","Y","MIXED","EQUIVALENT","UNCERTAIN"):
            return "invalid"
        evidence=[*p["sources"],p["task"]["query"],p["task"]["current_context"],*p["task"]["facts"]]
        for field, texts in (("basis",evidence),("quote_x",[p["X"]]),("quote_y",[p["Y"]])):
            quote=v[field]
            if not isinstance(quote,str) or not quote.strip() or not any(isinstance(s,str) and quote in s for s in texts):
                return "invalid"
        return v["verdict"] if isinstance(v["reason"],str) and v["reason"].strip() else "invalid"
    except (ValueError, TypeError,KeyError,AttributeError):
        return "invalid"

with t.probe.runner_lock(run/"runner.lock"):
    t.probe.freeze(private/"FROZEN.json",pin)
    engine=t.run_path(str(t.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    engine.__init__.__globals__.update(RUN=run,PRIVATE=private)
    replies=engine(pin).stage("Behavior",jobs)
    rows=[]
    groups={}
    for item,k in keys.items():
        u=k["uid"]; group=groups.setdefault(cards[u]["group"],len(groups))
        row=dict(item=item,group=group,readings=[])
        for track in t.TRACKS:
            vals=[]
            for arm in ("KEEP","EMPTY"):
                g=grades[track].get(u,{}).get(arm,{})
                vals.append((g.get("match",{}) if track=="DetailedJudge" else g).get("matched") if g.get("status")=="OK" else None)
            row[track]=None if None in vals else vals[0]-vals[1]
        for order in orders:
            if k["missing"]: continue
            key=str(item),order
            r=replies[key]
            label=interpret(r["answer"],payloads[key]) if r["status"]=="OK" else "invalid"
            if label in ("X","Y"):
                if order=="swapped":label="X" if label=="Y" else "Y"
                label=k[label]
            row["readings"].append(label)
        labels=row["readings"]
        row["consensus"]=("missing" if not labels else "invalid" if "invalid" in labels else
                          labels[0] if labels[0]==labels[1] else "disagree")
        rows.append(row)
    receipts=[t.read(p) for p in run.glob("Behavior/visible/*/record.json")]
    out=dict(rows=rows,consensus=dict(Counter(r["consensus"] for r in rows)),physical=len(receipts),
             status=dict(Counter(r["status"] for r in receipts)),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts))
    t.probe.freeze(private/"SETTLED.json",out)
    print(json.dumps({k:v for k,v in out.items() if k!="rows"}))
