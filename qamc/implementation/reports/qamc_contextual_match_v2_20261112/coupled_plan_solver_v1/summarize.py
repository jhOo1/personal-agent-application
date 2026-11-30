"""Summarize common grades and allocation bounds by study and actual activation."""
from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BU = "beneficial_memory_usage"
ARMS = ("ORDINARY","COMPILED")


def cell(row, key, arm):
    grade = row["methods"][arm]["scores"].get(key,{})
    if grade.get("status")!="OK":
        return None
    if key=="DetailedJudge":
        return (grade.get("match") or {}).get("matched")
    if key=="Figure14Judge":
        return grade.get("matched")
    return int(grade["rating"]==3 if row["track"]==BU else grade["rating"]<3)


def aggregate(rows,key):
    assigned = [(r,*(cell(r,key,a) for a in ARMS)) for r in rows]
    paired = [(r,a,b) for r,a,b in assigned if a is not None and b is not None]
    size = lambda r:r["positions"] if r["benchmark"]=="RPEval" else 1
    totals = dict(allocated=len(rows),common=len(paired),positions=sum(size(r) for r,_,_ in paired),
                  ordinary=sum(a for _,a,_ in paired),compiled=sum(b for _,_,b in paired),
                  win=sum(b>a for _,a,b in paired),loss=sum(b<a for _,a,b in paired),
                  missing={a:sum(p[i+1] is None for p in assigned) for i,a in enumerate(ARMS)},
                  assigned_delta_bounds=[
                      sum((b if b is not None else 0)-(a if a is not None else size(r)) for r,a,b in assigned),
                      sum((b if b is not None else size(r))-(a if a is not None else 0) for r,a,b in assigned)])
    severity = defaultdict(Counter)
    if key=="DetailedJudge":
        for r,_,_ in paired:
            for arm in ARMS:
                g = r["methods"][arm]["scores"][key]
                for field in ("OPB","UPB","FM"):
                    if type(g.get(field)) in (int,float):
                        severity[arm][field] += g[field]
                        severity[arm][field+"_count"] += 1
    return dict(totals, severity=severity)


def summarize(rows):
    assert len(rows)==len({r["group"] for r in rows})==15
    cohorts = defaultdict(list)
    counts = defaultdict(Counter)
    for r in rows:
        typ = r["benchmark"]
        state = r["space"]["status"]
        counts[typ][state] += 1
        cohorts[(typ,r["track"])].append(r)
        if typ=="RPEval":
            cohorts[(typ,"all")].append(r)
    return dict(status=counts,metrics={
        "/".join((typ,track,metric)):dict(
            all=aggregate(cohort,metric),
            coupled=aggregate([r for r in cohort if r["space"]["status"]=="COUPLED"],metric))
        for (typ,track),cohort in cohorts.items()
        for metric in (("DetailedJudge","Figure14Judge") if typ=="RPEval" else ("PersistGPT","PersistQwen"))
    })


if __name__=="__main__":
    rows = json.loads((HERE/"RESULTS.json").read_bytes())["rows"]
    (HERE/"PAIRED.json").write_text(json.dumps(summarize(rows),sort_keys=True,indent=2)+"\n")
