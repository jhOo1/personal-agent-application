"""Cross-tabulate fixed-writer strict-pass changes for two evaluators of the same deliveries."""
import json
from collections import Counter
from pathlib import Path
import argparse
from full_pass_groups import full_pass


def arm_bounds(results, uid, n):
    bounds=[]
    for arm in ("KEEP","EMPTY"):
        scores=[]
        for track in ("DetailedJudge","Figure14Judge"):
            grade=results["grades"][track].get(uid,{}).get(arm,{})
            value=grade.get("match",{}) if track=="DetailedJudge" else grade
            scores.append(value.get("matched") if grade.get("status")=="OK" and value else None)
        bounds.append(full_pass(scores,n))
    return bounds


def change(bounds):
    k,e=bounds
    low,high=k[0]-e[1],k[1]-e[0]
    return "unknown" if low!=high else {-1:"loss",0:"tie",1:"gain"}[low]


def summarize(root):
    def read(relative):
        return json.loads((root/relative).read_bytes())
    g=read("qamc_p_fixed_writer_history_v1_independent/private/SETTLED.json")
    q=read("qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")
    cards=read("figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    assert set(g["writers"])==set(q["writers"]) and len(q["writers"])==58
    joint=Counter()
    passes={judge:[[0,0],[0,0]] for judge in ("Qwen","GPT-4.1")}
    for u in q["writers"]:
        n=cards[u]["positions"]
        qb,gb=arm_bounds(q,u,n),arm_bounds(g,u,n)
        for judge,arms in (("Qwen",qb),("GPT-4.1",gb)):
            for total,bound in zip(passes[judge],arms):
                for i in (0,1):
                    total[i]+=bound[i]
        joint[change(qb),change(gb)]+=1
    cross={a:{b:joint[a,b] for b in ("gain","tie","loss","unknown")} for a in ("gain","tie","loss","unknown")}
    return dict(qwen_rows_gpt_columns=cross, full_pass_bounds_keep_then_empty=passes)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("restored_run_root",type=Path)
    print(json.dumps(summarize(p.parse_args().restored_run_root),indent=2))
