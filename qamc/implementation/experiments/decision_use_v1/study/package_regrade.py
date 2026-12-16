"""Join the verified and direct policies by case key and original answer."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from confirmation_results import require
from support_results import load
import unified_grading_results as baseline
from replay_regrade import report


def records():
    rows,qwen,routes=baseline.recover()
    new=load("light_grading")
    require(new["source"]=="a48751e6f625ea506cf00dd4c961d8e767c6f8f1cc290c136810b590fcca111a"
            and new["reused"]=={} and set(new["grades"])==set(baseline.EXTRA),"Grade roster drift")
    allkeys={r["label"] for r in rows}
    direct={k:v["grade"] for k,v in load("selected_direct")["rows"].items() if k in allkeys}
    require(len(direct)==42 and sum(routes.get(k)=="specialist" for k in direct)==34,
            "Unexpected selection")
    prev={baseline.SOURCE:qwen,**load("unified_grading")["judges"]}
    out=dict(clusters=[r["question"] for r in rows],grades={})
    def fields(g):
        return [g["Macro"],g["UPB"]]
    for j,original in prev.items():
        grades=out["grades"][j]=[]
        source=j==baseline.SOURCE
        if not source:
            require(set(new["grades"][j])==set(direct),"Missing selected grades")
        for row in rows:
            k=row["label"]
            if k not in routes and k not in direct:
                continue
            if k in routes:
                old=original[k]["v41"]
                verified=original[k]["candidate"]
            else:
                old=verified=row["scores"]["v41"] if source else new["grades"][j][k]["v41"]
            light=verified
            if k in direct:
                light=direct[k] if source else new["grades"][j][k]["candidate"]
            baseline.validate(dict(v41=old,candidate=light),row["positions"])
            grades.append([row["question"],fields(old),fields(verified),fields(light)])
    return out


def files():
    data=records()
    require(report(data)==load("light_regrade_stats"),"Different grader results")
    return {"regrade.json":json.dumps(data,separators=(",",":"))+"\n",
            "replay_regrade.py":Path(__file__).with_name("replay_regrade.py").read_text(encoding="utf8")}


if __name__=="__main__":
    stats=report(records())
    for j,row in stats.items():
        print(j,row)
    if "--save" in sys.argv:
        Path(__file__).resolve().parent.parent.joinpath("light_regrade_stats.json").write_text(
            json.dumps(stats,indent=2)+"\n",encoding="utf8")
