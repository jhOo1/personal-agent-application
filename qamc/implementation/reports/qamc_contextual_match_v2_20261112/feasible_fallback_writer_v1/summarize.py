"""Aggregate all allocated assignments with the same six grades required for each row."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json

def read(path):
    return json.loads(path.read_bytes())

def score(root):
    run=read(root/"feasible_fallback_writer_v1/private/SETTLED.json")
    old=read(root/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    table=defaultdict(Counter)
    bounds=defaultdict(Counter)
    group_deltas=defaultdict(Counter)
    for uid in run["writers"]:
        rows=[table["all"],table[cards[uid]["stratum"]]]
        n=len(cards[uid]["sources"])
        for row in rows:
            row["assigned"]+=1
        values={}
        severity={}
        for t,prefix in (("DetailedJudge","Detailed"),("Figure14Judge","Figure14")):
            for arm,g in (("KEEP",old),("GENERAL",run),("FEASIBLE",run)):
                grade=g["grades"][t].get(uid,{}).get(arm,{})
                if grade.get("status")=="OK":
                    if t=="DetailedJudge":
                        for metric in ("OPB","UPB","FM"):
                            severity[metric,arm]=grade.get(metric)
                    v=grade["match"] if t=="DetailedJudge" else grade
                    assert v["positions"]==n and 0<=v["matched"]<=n
                    values[prefix,arm]=v["matched"]
            for ref in ("KEEP","GENERAL"):
                bounds[prefix,ref]["lower"]+=values.get((prefix,"FEASIBLE"),0)-values.get((prefix,ref),n)
                bounds[prefix,ref]["upper"]+=values.get((prefix,"FEASIBLE"),n)-values.get((prefix,ref),0)
        if len(values)==6:
            for track in ("Detailed","Figure14"):
                for ref in ("GENERAL","KEEP"):
                    group_deltas[track,ref][cards[uid]["group"]]+=values[track,"FEASIBLE"]-values[track,ref]
            for row in rows:
                row["common"]+=1
                row["positions"]+=n
                for metric in ("OPB","UPB","FM"):
                    if all(type(severity.get((metric,a))) is int for a in ("KEEP","GENERAL","FEASIBLE")):
                        row[metric+"_common"]+=1
                        for a in ("KEEP","GENERAL","FEASIBLE"):
                            row[metric+"_"+a]+=severity[metric,a]
                for (track,arm),v in values.items():
                    row[f"{track}_{arm}"]+=v
                    row[f"{track}_{arm}_perfect"]+=int(v==n)
    usage=run["usage"]
    writer_cost=defaultdict(Counter)
    for x in usage:
        if x["unit"]["stage"]=="Writer":
            arm=x["unit"]["method"]
            writer_cost[arm]["requests"]+=1
            for k in ("prompt_tokens","completion_tokens"):
                writer_cost[arm][k]+=(x.get("usage") or {}).get(k,0)
    leave_one_out={}
    for (track, ref), group in group_deltas.items():
        total=sum(group.values())
        leave_one_out[track+"_vs_"+ref]=dict(groups=len(group),positive=sum(v>0 for v in group.values()),
            negative=sum(v<0 for v in group.values()),tie=sum(v==0 for v in group.values()),
            minimum=total-max(group.values()),maximum=total-min(group.values()))
    return dict(table=table,writer_usage=writer_cost,group_sensitivity=leave_one_out,all_assigned_net_bounds={"_vs_".join(k):v for k,v in bounds.items()},
                requests=len(usage),status=Counter(x["status"] for x in usage),
                reported_tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in usage),
                unknown_usage=sum(not x.get("usage") for x in usage))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development_runs",type=Path)
    print(json.dumps(score(parser.parse_args().development_runs),indent=2,sort_keys=True))
