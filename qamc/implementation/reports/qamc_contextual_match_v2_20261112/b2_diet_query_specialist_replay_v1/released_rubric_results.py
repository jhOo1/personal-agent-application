"""Report original aggregator output with per-field denominators and paired contrasts."""
from collections import Counter
from runpy import run_path
import sys
from released_rubric_anchor import HERE,REPO,RUN,STAGES,read

def summarize():
    sys.path.insert(0,str(REPO/"src"))
    from qamc.contextual_match.rpeval_author_aggregation import replay, load_functions, METRICS
    tools=run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))
    parse=tools["author_parser"]()
    lib=load_functions(tools["EVAL"],True)
    cells=read(RUN/"private/SETTLED.json")
    result={}
    for stage in STAGES:
        obj={}
        counts=Counter()
        for u,arms in cells[stage].items():
            obj[u]={}
            for a,rec in arms.items():
                counts[a,rec["status"]]+=1
                try:
                    data=parse(rec["answer"]) if rec["status"]=="OK" else {}
                    if not isinstance(data,dict):
                        raise ValueError("unexpected returned type")
                except (ValueError,TypeError):
                    counts[a,"author_parse_failed"]+=1
                    data={}
                obj[u][a]=data
        sums={}
        for metric in METRICS:
            vals=[tuple(lib["_to_int_0_5"](arms[a].get(metric)) for a in ("anchor","rp")) for arms in obj.values()]
            valid=[v for v in vals if None not in v]
            sums[metric]=dict(n=len(valid),anchor=sum(a for a,b in valid),rp=sum(b for a,b in valid))
        result[stage]={"paired":sums}
        for a in ("anchor","rp"):
            entries=[dict(judge_result=arms[a]) for arms in obj.values()]
            result[stage][a]=dict(full_boolean=sum(type(e["judge_result"].get("full_match")) is bool for e in entries),
                match_present=sum(lib["_nm_pair"](e["judge_result"].get("match"))[1]>0 for e in entries),
                status={k:v for (arm,k),v in counts.items() if arm==a},
                released_summary=replay(tools["EVAL"],entries,True)["author_summary"])
    records=[read(p) for t in STAGES for p in (RUN/t/"visible").glob("*/record.json")]
    result["physical"]=dict(count=len(records),statuses=dict(Counter(r["status"] for r in records)),
        reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
        missing_usage=sum(r.get("usage") is None for r in records))
    return result

if __name__=="__main__":
    import json
    print(json.dumps(summarize(),indent=2))
