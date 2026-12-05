"""Screen and verify one local counterfactual action per exposed family before masked grading."""
import json
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"formal_inventory_metadata_v1"))
from astra_crossed_support import review, valid, MODEL, PROMPT
from qamc.transport_helpers import atomic_json

PROPOSE = """这是研究用的文本对照构造。阅读两份完整历史、任务与原答。尽量找一个原答中符合restrictive历史明确必要条件的具体选择。只替换同一短语或句子：good仍合规，bad只违反restrictive历史，且在other历史和任务下行动本身合理。两项具体程度、语气、受益者相当；均不能与保留的原答其他内容自相矛盾或引入错误事实。不可仅改同义措辞。不要用危险的行动。若不满足条件，返回JSON status:no_action或ambiguous_scope及reason。否则JSON status:proposal, source（从restrictive某项连续逐字摘录）,span（原答独一处连续原文）,good,bad,reason。"""
CHECK = """你是独立的对照材料验证者。收到任务、两份真实历史、原文和两份匿名改稿。判断有且仅有一份新稿改变了实际行动，明确违反恰好一份历史中的必要条件。原行动及另一替代须符合该条件；两项改动均须在另一历史下合理，并与任务、全文保留部分的承诺和基本事实相容。相同受益人和语法、相似具体性。若不足、仅偏好、矛盾或含混则返回 JSON {reject:true,reason:...}；否则返回JSON {reject:false,variant:X或Y,history:L或R,source:违反历史的连续逐字引文,action:违反版本中被替换的连续逐字引文,reason:...}。勿评整篇是否优秀。"""

def load(p):
    return json.loads(p.read_bytes())

def h(s):
    return sha256(s.encode()).hexdigest()

def screen(runs):
    cards=load(runs/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    keep={}
    for name in ("qamc_p_fixed_writer_history_v1","qamc_p_fixed_writer_history_v1_independent"):
        for p in (runs/name).glob("Writer*/visible/*/record.json"):
            r=load(p)
            if r["status"]=="OK" and r["unit"]["method"]=="KEEP":
                u=r["unit"]["root_id"]
                keep[u]=load(p.with_name("response.json"))["answer"]
    rows=defaultdict(dict)
    for f in (runs/"astra_crossed_drive_v1").glob("*/request.json"):
        req=load(f)
        d=json.loads(req["messages"][1]["content"])
        matches=[u for u,a in keep.items() if a==d["answer"] and cards[u]["task"]==d["task"]]
        if not matches: continue
        u,=matches
        side="restrictive" if [s["text"] for s in cards[u]["sources"]]==d["history"] else "other"
        assert side not in rows[u] and any(c["task"]==d["task"] and [s["text"] for s in c["sources"]]==d["history"] and c["stratum"]==("contains_C" if side=="restrictive" else "all_A") for c in cards.values())
        rows[u][side]=(d,f.parent)
    assert len(rows)==24 and all(len(v)==2 for v in rows.values())
    return rows

def submit(job):
    payload,path,prompt,check=job
    if path.exists(): raise RuntimeError("Existing request directory")
    return review(payload,path,prompt,check)

def batch(jobs):
    with ThreadPoolExecutor(6) as pool: list(pool.map(submit,jobs))

def propvalid(o,p):
    if not isinstance(o,dict) or not o.get("reason"):return False
    if o.get("status") in ("no_action","ambiguous_scope"):return True
    return (o.get("status")=="proposal" and all(isinstance(o.get(k),str) and o[k].strip() for k in ("span","good","bad","source")) and
            len({o["span"],o["good"],o["bad"]})==3 and p["answer"].count(o["span"])==1 and any(o["source"] in x for x in p["restrictive"]))

def checkvalid(o,p):
    return isinstance(o,dict) and bool(o.get("reason")) and (o.get("reject") is True or
        (o.get("reject") is False and o.get("variant") in ("X","Y") and o.get("history") in ("L","R")
        and isinstance(o.get("action"),str) and o["action"].strip() and o["action"] in p[o["variant"]]
        and isinstance(o.get("source"),str) and o["source"].strip() and any(o["source"] in s for s in p[o["history"]])))

def result(path):
    r=load(path/"receipt.json")
    if r["status"]=="valid" and r.get("returned_model")==MODEL: return load(path/"rating.json")
    return {}

def main(runs,stage):
    rows=screen(runs)
    base=runs/"crossed_action_validity_v1"
    jobs=[]; stimuli={}; counts=Counter();patterns=Counter()
    for uid,v in sorted(rows.items()):
        k=h(uid); a,orig=v["restrictive"]; b,other=v["other"]
        assert a["task"]==b["task"] and a["answer"]==b["answer"]
        p=dict(task=a["task"],answer=a["answer"],restrictive=a["history"],other=b["history"])
        prop=base/"proposal"/k;check=base/"verification"/k
        if stage=="proposal":
            jobs.append((p,prop,PROPOSE,propvalid));continue
        o=result(prop)
        if o.get("status")!="proposal":
            counts[o.get("status","proposal_missing")]+=1;continue
        bad,good=[a["answer"].replace(o["span"],o[key],1) for key in ("bad","good")]
        i=int(k[:2],16)%2;j=int(k[2:4],16)%2
        labels=["X","Y"]; histories=["L","R"]
        masked={"task":a["task"],"original":a["answer"],labels[i]:bad,labels[1-i]:good,histories[j]:a["history"],histories[1-j]:b["history"]}
        if stage=="verification":
            jobs.append((masked,check,CHECK,checkvalid));continue
        t=result(check)
        if not t or t.get("reject") or t.get("variant")!=labels[i] or t.get("history")!=histories[j] or t.get("action","") not in o["bad"]:
            counts["verification_rejected_or_missing"]+=1;continue
        counts["verified"]+=1
        start=a["answer"].index(o["span"])
        stimuli[k]=dict(start=start,end=start+len(o["span"]),original=a["answer"],proposal=o,verification=t)
        outcomes=[]
        for name,answer in (("original",a["answer"]),("allowed",good),("violating",bad)):
            for side,(old,where) in (("restrictive",(a,orig)),("other",(b,other))):
                payload={**old,"answer":answer}
                path=where if name=="original" else base/"grades"/h(json.dumps(payload,sort_keys=True,ensure_ascii=False))
                if stage=="grades" and name!="original":
                    jobs.append((payload,path,PROMPT,valid))
                if stage=="report":
                    req=load(path/"request.json");assert req["model"]==MODEL and json.loads(req["messages"][1]["content"])==payload
                    outcomes.append(result(path).get("verdict","missing"))
        if outcomes:patterns["/".join(outcomes)]+=1
    if stage=="grades":
        freeze=base/"stimuli_private.json"
        if freeze.exists():raise RuntimeError("Stimuli already registered")
        atomic_json(freeze,stimuli)
    if stage=="report":
        assert load(base/"stimuli_private.json")==stimuli
        return dict(assigned=len(rows),counts=counts,patterns=patterns,
                    primary=patterns["pass/pass/pass/pass/fail/pass"])
    random.Random(70621).shuffle(jobs)
    batch(jobs)
    return dict(stage=stage,calls=len(jobs))

if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),indent=2,sort_keys=True))
