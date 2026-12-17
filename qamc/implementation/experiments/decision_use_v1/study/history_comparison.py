"""Pair direct controls with the same Qwen main-system answers and declared question clusters."""
from collections import defaultdict
from pathlib import Path
from runpy import run_path
import json


def compare(main, controls, interval, judge=0):
    assert judge in (0,1)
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
        sets["all"].append(x)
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
    if judge==0:
        assert [out[g]["correct"][2] for g in ("single","multi_ignore","multi_use","all")]==[259,113,102,474]
        assert out["multi_use"]["delta"]==[16.11,5.62,27.32]
    else:
        assert out["all"]["correct"][2]==479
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
