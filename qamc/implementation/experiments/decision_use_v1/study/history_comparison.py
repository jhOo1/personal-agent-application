"""Compare each backbone with its own two direct controls, paired by presentation."""
from collections import defaultdict
from pathlib import Path
from runpy import run_path
import json


def compare(main, controls, interval, judge=0):
    assert judge in (0,1,2,3)
    rows = controls["rows"]
    assert controls["arms"]==["none","full"] and len(rows)==len(main)==600
    assert all(r[:2]==m[:2] for r,m in zip(rows,main,strict=True))
    assert controls["fields"]==["Micro","Macro","Judge","FB","UPB","RII","LF","VG"]
    assert set(r[0] for r in rows)==set(range(185)) and sum(r[1] for r in rows)==1906
    sets = defaultdict(list)
    for (q, n, (none,full)), m, uses in zip(rows,main,controls["uses"],strict=True):
        assert type(uses) is int and 0<=uses<=n
        arms=[none,full,m[-1][judge]]
        for s in arms:
            assert 0<=s[0]<=n and s[1]==int(s[0]==n) and len(s)==8
        if n>1:
            assert uses<n
        x=(q, [a[1] for a in arms])
        sets["single" if n==1 else ("multi_use" if uses else "multi_ignore")].append(x)
        if n>1 and uses:
            sets["one" if uses==1 else "several"].append(x)
        sets["all"].append(x)
    for label in ("one","several"):
        assert len(sets[label])==(78 if label=="one" else 102)
    out={}
    for k,items in sets.items():
        scores=list(zip(*(a for _,a in items)))
        result=dict(n=len(items),correct=list(map(sum,scores)))
        for m,label in enumerate(("none","full")):
            strata=defaultdict(list)
            for q,a in items:
                strata[q].append(a[2]-a[m])
            result[label]=interval([sum(s) for s in strata.values()],[len(s) for s in strata.values()])
        byq=defaultdict(list)
        win=loss=covered=0
        for q,(none,full,qamc) in items:
            any_direct=max(none,full)
            covered+=any_direct
            win+=qamc>any_direct
            loss+=qamc<any_direct
            byq[q].append(qamc-any_direct)
        result.update(union=covered,wins=win,losses=loss,questions=len(byq),
                      delta=interval([sum(c) for c in byq.values()],[len(c) for c in byq.values()]))
        assert win-loss==result["correct"][2]-covered
        out[k]=result
    for name in ("one","several"):
        selected=[m for m,u in zip(main,controls["uses"],strict=True)
                  if m[1]>1 and u and (u==1)==(name=="one")]
        out[name]["published"]=max(sum(m[c][judge][1] for m in selected) for c in range(2,6))
    if judge==0:
        assert [out[g]["correct"][2] for g in ("single","multi_ignore","multi_use","all")]==[259,113,102,474]
        assert out["multi_use"]["delta"]==[16.11,5.62,27.32]
    elif judge==1:
        assert out["all"]["correct"][2]==479
    else:
        assert out["all"]["correct"][2]==(457 if judge==2 else 465)
        assert out["multi_use"]["correct"][2]==(115 if judge==2 else 111)
        assert out["multi_use"]["delta"]==([21.11,10.80,31.32] if judge==2 else [6.11,-4.60,16.67])
        assert out["all"]["union"]==(493 if judge==2 else 515)
    return out


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    with (root/"two_writer_scores.json").open() as f:
        main=json.load(f)
    data=json.loads((root/"history_endpoints.json").read_bytes())
    interval=run_path(str(root/"replay_letters.py"))["interval"]
    print("Qwen",json.dumps(compare(main,data,interval)))
    second = root/"history_endpoints_glm.json"
    if second.exists():
        gl=json.loads(second.read_bytes())
        assert all(gl[k]==data[k] for k in ("prompt","fields","arms","uses","grades","draws"))
        print("GLM",json.dumps(compare(main,gl,interval,1)))
    for j,name in enumerate(("history_endpoints_ds.json","history_endpoints_ds_glm.json"),2):
        ds=json.loads((root/name).read_bytes())
        assert all(ds[k]==data[k] for k in ("prompt","fields","arms","uses","draws"))
        print(name,json.dumps(compare(main,ds,interval,j)))
