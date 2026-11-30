"""Compute exact paired and assigned-denominator results from a settled public export."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("FULL", "ISOLATED")
TRACKS = ("DetailedJudge", "Figure14Judge")


def match(row, arm, track):
    score = row["methods"][arm]["score"].get(track, {})
    if score.get("status") != "OK":
        return None
    if track == TRACKS[0]:
        assert score["match"]["positions"] == row["positions"]
        return score["match"]["matched"]
    assert score["positions"] == row["positions"]
    return score["matched"]


def aggregate(rows, track):
    pairs = [(row, *(match(row, arm, track) for arm in ARMS)) for row in rows]
    common = [(r,f,i) for r,f,i in pairs if f is not None and i is not None]
    refs = ("IPE_C","RPR_PAPER_FULL","TASK_ONLY")
    rating_key = "detailed" if track == TRACKS[0] else "figure"
    reference_rows = {
        method:[(r,f,i,r["old"][method][rating_key]) for r,f,i in common
                if r["old"][method].get(rating_key) is not None]
        for method in refs
    }
    severity = {}
    metrics = ("OPB","UPB","FM") if track == TRACKS[0] else ("UPB","FB","RII","LF","VG","Judge")
    for arm in ARMS:
        scores = [r["methods"][arm]["score"][track] for r,_,_ in common]
        severity[arm] = {}
        for metric in metrics:
            values = [s.get("severity", s).get(metric) for s in scores]
            numeric = [v for v in values if type(v) in (int,float)]
            severity[arm][metric] = {"sum":sum(numeric),"tasks":len(numeric)}
    # Unknown matches could occupy any value in the corresponding author denominator.
    low = sum((i if i is not None else 0) - (f if f is not None else r["positions"]) for r,f,i in pairs)
    high = sum((i if i is not None else r["positions"]) - (f if f is not None else 0) for r,f,i in pairs)
    return dict(assigned=len(rows), assigned_positions=sum(r["positions"] for r in rows),
                common=len(common), common_positions=sum(r["positions"] for r,_,_ in common),
                full=sum(f for _,f,_ in common), isolated=sum(i for _,_,i in common),
                win=sum(i>f for _,f,i in common), loss=sum(i<f for _,f,i in common),
                tie=sum(i==f for _,f,i in common), severity=severity, assigned_delta_bounds=[low,high],
                references={m:dict(tasks=len(items),positions=sum(r["positions"] for r,_,_,_ in items),
                                   full=sum(f for _,f,_,_ in items), isolated=sum(i for _,_,i,_ in items),
                                   archive=sum(a for _,_,_,a in items))
                            for m,items in reference_rows.items()})


def summarize(data):
    rows = data["rows"]
    groups = Counter(r["group"] for r in rows)
    assert len(groups) == len(rows) == 12
    subsets = {"all":rows, **{s:[r for r in rows if r["stratum"]==s] for s in "ABC"}}
    arms = {a:Counter(r["methods"][a]["status"] for r in rows) for a in ARMS}
    same = sum(a is not None and a==b for r in rows
               for a,b in [tuple(r["methods"][m]["answer_sha256"] for m in ARMS)])
    return dict(results={t:{s:aggregate(rs,t) for s,rs in subsets.items()} for t in TRACKS},
                goals=Counter(r["goal_status"] for r in rows), answers=arms, exact_same_answers=same)


if __name__ == "__main__":
    data = json.loads((HERE/"RESULTS.json").read_bytes())
    (HERE/"PAIRED.json").write_text(json.dumps(summarize(data),sort_keys=True,indent=2)+"\n")
