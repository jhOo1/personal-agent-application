"""Aggregate assigned outcomes, matched comparisons and exposure changes after generation."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import sys


def read(path):
    return json.loads(path.read_bytes())


def analyze(root):
    folder=root/"commissioned_soft_budget_v1"
    settled=read(folder/"private/SETTLED.json")
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    hashes={(u,a):h for u,a,h in read(folder/"private/FROZEN.json")["requests"]}
    ids=settled["rows"]
    methods=("FULL","HASH","RANKED")
    physical={}
    records=[]
    for p in folder.glob("*/visible/*/record.json"):
        record=read(p)
        records.append(record)
        if p.parents[2].name=="Writer":
            physical[record["request_sha256"]]=p
    sent=defaultdict(Counter)
    exposure=defaultdict(Counter)
    for uid in ids:
        c=cards[uid]
        order=re.search(r"【intent】[：:]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        assert len(order)==len(c["sources"])
        roles={s["memory_id"]:v for s,v in zip(c["sources"],order,strict=True)}
        for arm in methods:
            p=physical[hashes[uid,arm]]
            packet=json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
            for rec in packet["history"]:
                mid=rec["memory_id"]
                actual=roles[mid]
                sent[arm][actual]+=1
                if packet["uses"]["influence"]["positions"].get(mid)=="B":
                    exposure[arm][actual]+=1
    # Reconstruct the corrected QAMC-P projection using the archived exporter order.
    base=Path(__file__).resolve().parent.parent
    corrected=read(base/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
    refs=read(base/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    original=sorted(u for u,c in cards.items() if c["domain"]=="RPEval")
    indexed=sorted(zip(original,refs,strict=True),key=lambda item:(item[1]["family"],item[1]["input_group"],item[1]["stratum"]))
    anchors={}
    for (u,ref),r in zip(indexed,corrected,strict=True):
        assert (ref["family"],ref["input_group"],ref["positions"],ref["stratum"])==(r["task"],r["task_history"],r["positions"],r["stratum"])
        assert ref["scores"]["RPR_PAPER_FULL"]==r["scores"]["rp"] and ref["scores"]["RELEASED_MEMADAPTER"]==r["scores"]["memadapter"]
        anchors[u]=r["scores"]["old"]
    totals={}
    for track,rows in settled["grades"].items():
        eligible={}
        for u in ids:
            g=rows[u]
            def parse(v):
                f=v.get("match") if track=="DetailedJudge" else v
                if v.get("status")!="OK" or not f or f.get("positions")!=cards[u]["positions"]:
                    return None
                return (f["matched"],(v if track=="DetailedJudge" else v.get("severity",{})).get("UPB"))
            eligible[u]={a:parse(g[a]) for a in methods}
        table={}
        for name,roster in (("all",ids),("rank_differs",[u for u in ids if hashes[u,"HASH"]!=hashes[u,"RANKED"]])):
            good=[u for u in roster if all(eligible[u][a] is not None for a in methods)]
            stats={}
            for a in methods:
                valid=[u for u in roster if eligible[u][a] is not None]
                known=sum(eligible[u][a][0] for u in valid)
                score=sum(eligible[u][a][0] for u in good)
                deltas=[eligible[u][a][0]-eligible[u]["FULL"][0] for u in good]
                upb=[eligible[u][a][1] for u in good]
                stats[a]=dict(match=score,perfect=sum(eligible[u][a][0]==cards[u]["positions"] for u in good),
                              upb=sum(upb) if all(type(v)==int for v in upb) else None,
                              omit_best_vs_full=sum(deltas)-max(deltas) if good else None,
                              assigned_bounds=[known,known+sum(cards[u]["positions"] for u in roster if u not in valid)])
            t=0 if track=="DetailedJudge" else 1
            assert all(anchors[u][t] is not None for u in good)
            table[name]=dict(assigned=len(roster),common=len(good),positions=sum(cards[u]["positions"] for u in good),
                             archived_anchor=sum(anchors[u][t] for u in good),methods=stats)
        totals[track]=table
    return dict(results=totals,author_strata=Counter(cards[u]["stratum"] for u in ids),actual_roles_in_history=sent,actual_roles_among_predicted_support=exposure,
                physical_statuses=Counter(r["status"] for r in records),reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                unknown_usage=sum(not r.get("usage") for r in records),dispatch=settled["stats"],delivered=settled["delivered"])


if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2))
