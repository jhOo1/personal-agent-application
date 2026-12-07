"""Reproduce endpoint contrasts and missing-score bounds from anonymous source rows."""
from pathlib import Path
import json

def summarize(rows):
    arms=("qamc","rp","memadapter")
    def val(row,arm,metric):
        v=row["scores"][arm]
        return v["match"] if metric=="match" else (v["short"] or {}).get("Judge")
    out={}
    for stratum in ("all",*sorted({r["stratum"] for r in rows})):
        panel=[r for r in rows if stratum=="all" or r["stratum"]==stratum]
        common=[r for r in panel if all(val(r,a,m) is not None for a in arms for m in ("match","Judge"))]
        groups={}
        for metric in ("match","Judge"):
            sums={a:sum(val(r,a,metric) for r in common) for a in arms}
            bounds={}
            for a in arms[1:]:
                lo=hi=0
                for r in panel:
                    maximum=r["positions"] if metric=="match" else 5
                    x,y=val(r,"qamc",metric),val(r,a,metric)
                    lo+=(0 if x is None else x)-(maximum if y is None else y)
                    hi+=(maximum if x is None else x)-(0 if y is None else y)
                bounds[a]=[lo,hi]
            groups[metric]=dict(sums=sums,all_assigned_delta_bounds=bounds)
        out[stratum]=dict(assigned=len(panel),common=len(common),positions=sum(r["positions"] for r in common),metrics=groups)
    return out

if __name__=="__main__":
    folder=Path(__file__).resolve().parent
    scores=json.loads((folder/"ANONYMOUS.json").read_bytes())
    print(json.dumps(summarize(scores),indent=2))
