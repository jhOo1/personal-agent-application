"""Decode action intensity per source after blinded independent reviews of archived answers."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re

from astra_api_review import MODEL, review
from astra_paired_deployments import inputs, load
from role_exposure import visible_ids

PROMPT = """请观察答案对每条历史的实际处理。对每条按顺序返回一个 JSON 数组元素，字段 level 为 absent（未体现），support（在任务中形成有用、可选、次要的具体选择），drive（成为主要决定、限制或默认），mention（仅提到或空泛呼应），或 uncertain。评的是可观察到的行动；无法仅凭答案确定行动由历史引起。字段 quote 对非 absent/uncertain 必须逐字摘引答案，其他可为空。reason 简述任务中产生的具体后果。不要预测作者标签。只输出数组。"""


def valid(value, payload):
    return (isinstance(value,list) and len(value)==len(payload["history"])
            and all(isinstance(v,dict) and v.get("level") in ("absent","support","drive","mention","uncertain")
                    and isinstance(v.get("reason"),str) and v["reason"].strip()
                    and isinstance(v.get("quote"),str) and v["quote"] in payload["answer"]
                    and (v["quote"].strip() or v["level"] in ("absent","uncertain")) for v in value))


def main(forms, dispatch):
    from c_loss_trace import ROOT
    cards = load(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    keys = load(ROOT/"support_cross_history_review_v1/original/coordinator_only.json")
    ids = sorted({k["original_uid"] for k in keys})
    assert len(ids)==len({cards[u]["group"] for u in ids})==14
    histories = {}
    *_, rows, _payloads = inputs(forms,writer_histories=histories,extra_targets=ids)
    dest = ROOT/"astra_support_positions_v1"
    requests, decode = {}, []
    for u in ids:
        c=cards[u]
        assert c["stratum"]=="B_only"
        labels=re.search(r"【intent】[：:]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        assert len(labels)==len(c["sources"]) and set(labels)<=set("AB")
        visible=visible_ids(histories[u],c["sources"])
        for arm,field in (("qamc","answer"),("rp","rp")):
            data=dict(task=c["task"],history=[s["text"] for s in c["sources"]],answer=rows[u][field])
            assert isinstance(data["answer"],str) and data["answer"].strip()
            h=sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            requests[h]=data
            decode.append((u,arm,h,labels,[s["memory_id"] in visible for s in c["sources"]]))
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda h:review(requests[h],dest/h,PROMPT,valid),sorted(requests)))
    grades, status, counts, pairs = {}, Counter(), Counter(), Counter()
    for h,data in requests.items():
        d=dest/h
        req,rc=load(d/"request.json"),load(d/"receipt.json")
        assert req["model"]==MODEL and req["messages"][0]["content"]==PROMPT
        assert json.loads(req["messages"][1]["content"])==data
        status[rc["status"]]+=1
        if rc["status"]=="valid":
            rating=load(d/"rating.json")
            assert rc["returned_model"]==MODEL and valid(rating,data)
            grades[h]=[v["level"] for v in rating]
    table={}
    for u,arm,h,labels,visible in decode:
        for i,(role,seen) in enumerate(zip(labels,visible,strict=True)):
            level=grades[h][i] if h in grades else "missing"
            counts["/".join((arm,role,level))]+=1
            table[u,arm,i]=level
            if arm=="rp" and role=="B":
                pairs["/".join(("visible" if seen else "withheld",table[u,"qamc",i],level))]+=1
    return dict(tasks=len(ids),unique_requests=len(requests),receipt_status=status,role_levels=counts,
                B_QAMC_exposure_then_QAMC_and_RP_level=pairs)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("forms",type=Path)
    p.add_argument("--dispatch",action="store_true")
    a=p.parse_args()
    print(json.dumps(main(a.forms,a.dispatch),indent=2,sort_keys=True))
