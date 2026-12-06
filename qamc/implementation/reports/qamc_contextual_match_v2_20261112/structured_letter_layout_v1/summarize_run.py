"""Summarize fresh matched generation, with original native fallback for all other letters."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
module=run_path(str(HERE.parent/"selectivity_withdrawal_v1/summarize.py"))
metrics,fields,read=module["metrics"],[*module["FIELDS"],"joint"],module["read"]


def summarize(repo):
    base=HERE.parent.name
    root=repo/"runs"/base
    settled=read(root/HERE.name/"private/SETTLED.json")
    cells={(r["uid"],r["method"]):metrics(r) for r in settled["rows"]}
    active={u for u,k in cells}
    original=read(root/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"]
    gate=read(repo/"reports"/base/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
    ids={r["uid"] for r in original}
    assert len(active)==18 and len(ids)==31 and active<=ids
    for r in gate:
        u=r["uid"]
        if u in ids and r["method"]=="GEPA_SELECTED_BOUNDS":
            cells[u,"GATE"]=metrics(r)
            if u not in active:
                for k in ("ORIGINAL","STRUCTURED","ARCHIVED"):
                    cells[u,k]=metrics(r)
    for r in original:
        if r["uid"] in active and r["method"]=="WITHDRAW":
            cells[r["uid"],"ARCHIVED"]=metrics(r)
    def table(roster,arms):
        common=[u for u in sorted(roster) if all(cells[u,k] is not None for k in arms)]
        assert all(len({cells[u,k][1:4:2] for k in arms}) == 1 for u in common)
        sums={}; bounds={}
        for k in arms:
            sums[k]=dict(((field,sum(cells[u,k][i] for u in common)) for i,field in enumerate(fields)))
            valid=[cells[u,k][-1] for u in roster if cells[u,k] is not None]
            bounds[k]=[sum(valid),sum(valid)+len(roster)-len(valid)]
        transitions=Counter("".join(str(cells[u,k][-1]) for k in arms) for u in common)
        return dict(assigned=len(roster),common=len(common),totals=sums,transitions=transitions,bounds=bounds)
    groups={r["uid"]:r["group"] for r in original if r["uid"] in active}
    profiles=[table([u for u,g in groups.items() if g==group],("ORIGINAL","STRUCTURED"))
              for group in sorted(set(groups.values()))]
    ledger=settled["ledger"]
    return dict(profiles=profiles,compiled=table(active,("ORIGINAL","STRUCTURED")),whole=table(ids,("ORIGINAL","STRUCTURED","GATE")),
                historical=table(active,("ARCHIVED","ORIGINAL","STRUCTURED")),
                request_status=Counter(r["status"] for r in ledger),stats=settled["stats"],
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
