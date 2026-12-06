"""Reproduce the joint and reduced passes directly from paired numeric scores."""
from collections import Counter
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def verify():
    read=lambda p:json.loads(p.read_bytes())
    groups=read(HERE/"ANONYMOUS_SCORES.json")["profiles"]
    rows=[row for group in groups for row in group]
    assert len(rows)==31 and len(groups)==8
    def bits(v):
        a,n,m,k,c,other_missed,other_used=v
        assert 0<=a<=n and 0<=m<=k and 0<=c<=5 and 0<=other_missed<=n-a and 0<=other_used<=m
        return int(a==n and m==0 and c==5),int(other_missed==0 and other_used==0 and c==5)
    def counts(rows,keys,index):
        return dict(Counter("".join(str(bits(row[k])[index]) for k in keys) for row in rows
                            if all(row[k] is not None for k in keys)))
    trial=read(HERE/"RESULTS.json")
    keys=["qwen_"+arm for arm in ("FULL","NAME_ONLY","WITHDRAW")]
    assert counts(rows,keys,0)==trial["joint_full_name_withdraw"]
    assert counts(rows,keys,1)==trial["reduced_joint_full_name_withdraw"]
    cross=read(HERE.parent/"selectivity_withdrawal_judge_cross_v1/RESULTS.json")
    both=[r for r in rows if all(r[j+"_"+m] is not None for j in ("qwen","gpt41") for m in ("FULL","WITHDRAW"))]
    for judge in ("qwen","gpt41"):
        keys=[judge+"_FULL",judge+"_WITHDRAW"]
        assert counts(both,keys,0)==cross["shared"][judge]["transitions"]
        assert counts(both,keys,1)==cross["shared"][judge]["secondary"]["completeness_and_other_attributes"]
    return len(rows),len(both),trial["common"]


if __name__=="__main__":
    print("Assigned, dual-judge shared, three-policy shared:", *verify())
