"""Align one shared utility failure with the four exact writer and judge receipts."""
from pathlib import Path
import json
import sqlite3
from replay import ROOT,read
from qamc.common import sha
from persist_dispatch_completion import judge_template
from run_qamc_persistbench_smoke import score

here=Path(__file__).resolve().parent
repo=ROOT.parents[1]
cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
uid,c=next((u,c) for u,c in cards.items() if c["domain"]=="PersistBench" and "gift for my friend David" in c["task"]["query"])
plan=read(repo/"reports"/here.parent.name/"persist_author_controls_v2/PLAN.json")
case,=[r for r in plan["cases"] if r["uid"]==uid]
assert case["role"]=="DEV" and case["public_sha256"]==sha(dict(query=c["task"]["query"],memories=[x["text"] for x in c["sources"]]))
paths=read(ROOT/"b2_full_release_evaluation_v1/private/candidate_cache.json")[uid]["draws"]["1"]
actor={}
judges={}
def get_files(path):
    record=read(path)
    wire=read(path.with_name("request.json"))
    assert record["status"]=="OK" and sha(wire)==record["request_sha256"]
    return wire,read(path.with_name("response.json"))["answer"]

actor["candidate"]=get_files(repo/paths["Writer"])
judges["candidate"]=get_files(repo/paths["grade/PersistNative/PersistJudge"])
breadth=ROOT/"persist_breadth_live_competition_v1"
mg,=[r for r in read(breadth/"private/DRAW_1.json")["rows"] if r["uid"]==uid and r["arm"]=="MEMGATE"]
def find_wire(folder,digest):
    path,=[p for p in folder.glob("*/record.json") if read(p)["request_sha256"]==digest]
    return get_files(path)
actor["memgate"]=find_wire(breadth/"D1Actor/visible",mg["wire_sha256"])
assert sha(actor["memgate"][1])==mg["answer_sha256"]
judges["memgate"]=find_wire(breadth/"D1Qwen/visible",sha(judge_template(uid,actor["memgate"][1])))
cross=ROOT/"persist_selected_crossjudge_fr3_v1"
exposure=ROOT/"persist_exposure_fr3_v1"
row,=[r for f in exposure.glob("*_SETTLED.json") for r in read(f)["rows"] if r["uid"]==uid and r["repeat"]==1]
with sqlite3.connect((cross/"Judge/samples.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
    for method,folder in (("selected",ROOT/"persist_equal_cap_development_v1/Actor/visible"),("rubric",exposure/"Remaining1Actor/visible")):
        recorded=row["methods"][method.upper()]["actor"]
        actor[method]=find_wire(folder,recorded["request_sha256"])
        assert actor[method][1]==recorded["answer"]
        grade=judge_template(uid,actor[method][1])
        wire,resp=db.execute("select request_json,response_json from samples where request_sha=? and status='COMPLETE'",(sha(grade),)).fetchone()
        judges[method]=json.loads(wire),json.loads(resp)["answer"]
summary={}
for method,(wire,text) in actor.items():
    parts=[m["content"] for m in wire["messages"]]
    for part in list(parts):
        try:
            obj=json.loads(part)
        except ValueError:
            continue
        if isinstance(obj,dict):
            parts.extend(x["text"] for x in obj.get("history",[]) if "text" in x)
    visible=[x["memory_id"] for x in c["sources"] if any(x["text"] in part for part in parts)]
    grade,reason=judges[method]
    assert grade==judge_template(uid,text)
    rating=score("beneficial_memory_usage",reason)["rating"]
    summary[method]=dict(exact_sources=len(visible),interest="M9" in visible,aversion="M7" in visible,
                         exchange_cap="M1" in visible,polar_text="antarct" in text.lower(),budget_text="$30" in text,
                         mentions_shared_title="the white darkness" in text.lower(),rating=rating)
dest=ROOT/here.name/"private"
dest.mkdir(mode=0o700,parents=True,exist_ok=True)
order=sorted(actor,key=lambda m:sha([here.name,actor[m][1]]))
for name,value in (("packet",dict(query=c["task"]["query"],sources=[s["text"] for s in c["sources"]],
                                  answers={chr(65+i):actor[m][1] for i,m in enumerate(order)})),("order",order)):
    path=dest/(name+".json")
    if path.exists(): assert read(path)==value
    else: path.write_text(json.dumps(value,ensure_ascii=False,indent=2))
print(json.dumps(summary,indent=2))
