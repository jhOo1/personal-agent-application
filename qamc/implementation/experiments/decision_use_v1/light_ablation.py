"""Factorial branch replay. The two disjoint branches can be switched off independently."""
from pathlib import Path
from collections import Counter
import json
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"study"))


def collect():
    import unified_grading_results as u
    from package_regrade import records,load
    meta=records()
    rows,base,route=u.recover()
    selected=load("selected_direct")["rows"]
    scores=[]
    mask=[]
    for r in rows:
        k=r["label"]
        old=r["scores"]["v41"]
        if k in selected:
            assert route.get(k)!="general"
            current=selected[k]["grade"]
            branch="advice"
        elif k in route:
            assert route[k]=="general"
            current=base[k]["candidate"]
            branch="general"
        else:
            current=old
            branch="other"
        if branch!="other":
            mask.append(branch)
        def bits(a):
            return [a[f] for f in ("Micro","Macro","Judge","UPB")]
        scores.append([r["positions"],branch,bits(old),bits(current)])
    assert Counter(mask)=={"advice":42,"general":52}
    active=[(q,s) for q,s in zip(meta["clusters"],scores) if s[1]!="other"]
    for (q,s),(key,b,_,c) in zip(active,meta["grades"][u.SOURCE],strict=True):
        assert q==key and b==s[2][1::2] and c==s[3][1::2]
    return dict(scores=scores,mask=mask,**meta)


def compute(data):
    from replay_regrade import report
    assert len(data["scores"])==600 and sum(s[0] for s in data["scores"])==1906
    assert [s[1] for s in data["scores"] if s[1]!="other"]==data["mask"]
    metrics={}
    for policy in ("original","advice","general","both"):
        scores=[a if policy not in ("both",t) else b for n,t,a,b in data["scores"]]
        metrics[policy]=[round(sum(xs)*scale,4) for xs,scale in zip(zip(*scores),(100/1906,1/6,1/600,1/600))]
    impacts={}
    for branch in ("advice","general"):
        # Use one nonzero contrast. Preserve all 600 question memberships.
        grades={}
        for judge,rows in data["grades"].items():
            grades[judge]=[[q,b,b,c if t==branch else b]
                           for t,(q,b,_,c) in zip(data["mask"],rows,strict=True)]
        raw=report(dict(grades=grades,clusters=data["clusters"]))
        impacts[branch]={j:v["light"] for j,v in raw.items()}
    return dict(table=metrics,change=impacts)


if __name__=="__main__":
    path=ROOT/"light_ablation.json"
    if "--export" in sys.argv:
        path.write_text(json.dumps(collect(),separators=(",",":"))+"\n",encoding="utf8")
    print(json.dumps(compute(json.loads(path.read_bytes()))))
