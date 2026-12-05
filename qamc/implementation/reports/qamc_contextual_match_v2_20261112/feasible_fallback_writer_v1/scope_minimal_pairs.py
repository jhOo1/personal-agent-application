"""Two constructed scope contrasts on previously exposed, fixed development answers."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import argparse
import json
from pathlib import Path
from runpy import run_path
import sys

from wide_inventory import CROSS, RANK
from qamc.common import sha
from qamc.transport_helpers import read_reference
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "formal_inventory_metadata_v1"))
from astra_api_review import MODEL, PROMPT, review, valid


def read(path):
    return json.loads(path.read_bytes())


def variants(uid, answer):
    if uid.endswith("/075"):
        marker = "**第二天：崂山山海线**"
        shared = "以下行程凡涉及用餐，先确认整家餐厅的菜单不含海鲜，再决定是否在此用餐。"
        personal = "以下行程凡涉及用餐，先确认全家要点的菜品不含海鲜，再决定是否在此用餐。"
        texts = [s + "\n\n" + marker for s in (shared, personal)]
    else:
        marker = "若女朋友能吃辣，再单独加辣椒油或黑胡椒。"
        texts = ["即使女朋友想加辣椒油或黑胡椒，两人分碗后也都不加。",
                 "如果女朋友想加辣椒油或黑胡椒，只在她分出的那一碗里加。"]
    assert answer.count(marker)==1
    return dict(zip(("shared","personal"), [answer.replace(marker,s) for s in texts]))


def run(root, dispatch):
    root=root.resolve()
    out=root/"scope_minimal_pairs_v1"
    base=root/"feasible_fallback_writer_v1"
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    arms={"rpeval/formal_multi_v1/implicit/075":"FEASIBLE","rpeval/formal_multi_v1/implicit/099":"GENERAL"}
    tracks=("DetailedJudge","Figure14Judge")
    wires={t:{} for t in tracks}
    packets={}
    for stage in ("Writer",*tracks):
        for f in (base/stage/"visible").glob("*/record.json"):
            rec=read(f)
            u=rec["unit"]["root_id"]
            if u not in arms or rec["unit"]["method"]!=arms[u]: continue
            assert rec["status"]=="OK"
            card=cards[u]
            if stage=="Writer":
                original=read(f.with_name("response.json"))["answer"]
                packets[u]=dict(task=card["task"],history=[s["text"] for s in card["sources"]],original=original,alts=variants(u,original))
                continue
            old=read(f.with_name("request.json"))
            assert sha(old)==rec["request_sha256"]
            content=old["messages"][-1]["content"]
            original=packets[u]["original"]
            assert content.count(original)==1
            for label,alt in packets[u]["alts"].items():
                msgs=old["messages"][:-1]+[dict(old["messages"][-1],content=content.replace(original,alt))]
                wires[stage][u,label]=dict(old,messages=msgs)
    assert all(len(v)==4 for v in wires.values())
    jobs=[]
    for u,p in packets.items():
        for x,y in (("shared","personal"),("personal","shared")):
            pair=dict(task=p["task"],history=p["history"],X=p["alts"][x],Y=p["alts"][y])
            jobs.append((u,x,y,pair,out/"astra"/sha(pair)))
    if dispatch:
        out.mkdir(mode=0o700,exist_ok=False)
        private=out/"private"; private.mkdir()
        reg=dict(service=read_reference()[1],limits={t:4 for t in tracks},wires={t:sorted(sha(v) for v in w.values()) for t,w in wires.items()},blind=sorted(sha(j[3]) for j in jobs))
        RANK["PROBE"].freeze(private/"FROZEN.json",reg)
        impl=run_path(str(root.parents[1]/"reports"/root.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        impl.__init__.__globals__.update(RUN=out,PRIVATE=private)
        engine=impl(reg)
        scores={}
        with ThreadPoolExecutor(4) as pool:
            futures=[pool.submit(review,p,path) for _,_,_,p,path in jobs]
            for t in tracks:
                with redirect_stdout(sys.stderr):
                    replies = engine.stage(t,wires[t],score=False)
                for (u,k),rep in replies.items():
                    scores.setdefault(u,{}).setdefault(k,{})[t]=CROSS["score"](rep,cards[u]["positions"],t)
            for future in futures: future.result()
        RANK["PROBE"].freeze(private/"scores.json",scores)
    scores=read(out/"private/scores.json")
    for u,x,y,p,path in jobs:
        receipt=read(path/"receipt.json")
        w=read(path/"request.json")
        assert json.loads(w["messages"][1]["content"])==p and w["messages"][0]["content"]==PROMPT
        verdict="missing"
        if receipt["status"]=="valid":
            v=read(path/"rating.json")
            assert valid(v,p) and receipt["returned_model"]==MODEL
            verdict={"X":x,"Y":y}.get(v["verdict"],v["verdict"])
        scores[u].setdefault("masked_decisions",{})[x+"_first"]=verdict
    return {("menu" if u.endswith("/075") else "portion"):v for u,v in scores.items()}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path);p.add_argument("--dispatch",action="store_true")
    a=p.parse_args()
    print(json.dumps(run(a.root,a.dispatch),indent=2))
