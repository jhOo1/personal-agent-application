"""Reproduce all full-release summaries from anonymized scores."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from statistics import median

HERE=Path(__file__).resolve().parent
ARMS=("QAMC","RP","DES2GEN","MEMADAPTER","MEMGATE")
FIELDS=("Micro","Macro","Judge","FB","UPB","RII","LF","VG")

def read(p):
    return json.loads(p.read_bytes())

def digest(v):
    return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def aggregate(data):
    rows=data["rows"]
    assert tuple(data["arms"])==ARMS
    assert len(rows)==600 and sum(r["positions"] for r in rows)==1906
    counts=Counter(r["track"] for r in rows)
    assert len(counts)==4 and set(counts.values())=={150}
    out={}
    cohorts={"all":rows,"single":[r for r in rows if r["track"].endswith("/single")],
             "multi":[r for r in rows if r["track"].endswith("/multi")]}
    for name,subset in cohorts.items():
        summary={"allocated":len(subset),"assigned_positions":sum(r["positions"] for r in subset),"metrics":{}}
        for f in FIELDS:
            def denominator(r):
                return r["positions"] if f=="Micro" else 1
            for r in subset:
                assert len(r["scores"])==len(ARMS)
                for v in r["scores"]:
                    x=v.get(f)
                    assert x is None or type(x) in (float,int) and 0<=x<=(denominator(r) if f in ("Micro","Macro") else 5)
            common=[r for r in subset if all(v.get(f) is not None for v in r["scores"])]
            sums={arm:sum(r["scores"][i][f] for r in common) for i,arm in enumerate(ARMS)}
            available={arm:sum(r["scores"][i].get(f) is not None for r in subset) for i,arm in enumerate(ARMS)}
            summary["metrics"][f]=dict(tasks=len(common),denominator=sum(denominator(r) for r in common),
                                        totals=sums,available=available)
        out[name]=summary
    return out

def from_private(repo):
    root=repo/"runs"/HERE.parent.name/HERE.name/"private"
    finished=read(root/"finished.json")
    assert all(sum(finished[a].values())==600 for a in ARMS)
    cat=read(repo/"reports"/HERE.parent.name/"native_full_coverage_catalog_v1/CURRENT.json")
    catalog=[c for c in cat["rows"] if c["benchmark"]=="rpeval"]
    rows=[]
    for c in catalog:
        fields=[]
        for a in ARMS:
            item=read(root/"scores"/(digest([c["uid"],a])+".json"))
            fields.append({k:item["scores"][k] for k in FIELDS if item["scores"].get(k) is not None})
        rows.append(dict(track=c["track"],positions=c["memory_count"],scores=fields))
    rows.sort(key=digest)
    data=dict(arms=ARMS,rows=rows)
    stats=aggregate(data)
    stats["settlement"]=finished
    receipts=[read(f) for f in (root/"transport/visible").glob("*/record.json")]
    stats["physical"]=dict(total=len(receipts),status=dict(Counter(r["status"] for r in receipts)),
                           stage=dict(Counter(r["unit"]["stage"] for r in receipts)),
                           tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in receipts))
    assert not any(r["status"]=="PENDING_DELIVERY_UNKNOWN" for r in receipts)
    for name,obj in (("ANONYMOUS.json",data),("RESULT.json",stats)):
        (HERE/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")

if __name__=="__main__":
    if len(sys.argv)==2:
        from_private(Path(sys.argv[1]).resolve())
    observed=aggregate(read(HERE/"ANONYMOUS.json"))
    recorded=read(HERE/"RESULT.json")
    assert all(v==recorded[k] for k,v in observed.items())
    for scope,v in observed.items():
        f=v["metrics"]["Micro"]
        print(scope,f["tasks"],f["denominator"],f["totals"])
