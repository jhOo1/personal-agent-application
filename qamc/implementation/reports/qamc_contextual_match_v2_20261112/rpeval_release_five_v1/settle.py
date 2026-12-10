"""Reproduce all full-release summaries from anonymized scores."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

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
            observed_by_method = {}
            for i, arm in enumerate(ARMS):
                observed = [r for r in subset if r["scores"][i].get(f) is not None]
                total = sum(r["scores"][i][f] for r in observed)
                n = sum(denominator(r) for r in observed)
                assigned = sum(denominator(r) for r in subset)
                max_per_unit = 1 if f in ("Micro", "Macro") else 5
                observed_by_method[arm] = {
                    "tasks": len(observed), "total": total, "denominator": n,
                    "assigned_total_bounds": [total, total + (assigned - n) * max_per_unit],
                }
            summary["metrics"][f]=dict(tasks=len(common),denominator=sum(denominator(r) for r in common),
                                        totals=sums,available=available,observed_by_method=observed_by_method)
        out[name]=summary
    return out

def readout(result):
    names = {"QAMC": "QAMC", "RP": "RP-Reasoner", "DES2GEN": "Des2Gen",
             "MEMADAPTER": "MemAdapter", "MEMGATE": "MemGate"}
    lines = ["# RPEval published generation tasks", "",
             "The frozen evaluation allocates 150 questions in each of the four explicit/implicit and single/multi splits to five systems. "
             "The 600 questions contain 1,906 preference positions and include development questions. Generation and grading use Qwen3.8-Flash. "
             "The project uses an adaptation of the single-preference author rubric and a separate Figure 14 rubric for multiple preferences. "
             "See [protocol and reuse rules](PROTOCOL.md).", ""]
    for scope, title in (("all", "Entire release"), ("single", "Single preference"), ("multi", "Multiple preferences")):
        metrics = result[scope]["metrics"]
        lines.extend(["## " + title, "",
                      "Every column compares the five methods on their common valid tasks for that measure. "
                      "Micro pools matched positions and Macro counts entirely correct answers. Higher accuracy and lower mean severity are better.", "",
                      "| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for arm in ARMS:
            row = [names[arm]]
            for field in FIELDS:
                entry = metrics[field]
                total, n = entry["totals"][arm], entry["denominator"]
                if not n:
                    row.append("unknown")
                elif field in ("Micro", "Macro"):
                    row.append(f"{total}/{n}")
                else:
                    row.append(f"{total/n:.2f}")
            lines.append("| " + " | ".join(row) + " |")
        lines.extend(["| Paired tasks | " + " | ".join(str(metrics[f]["tasks"]) for f in FIELDS) + " |", ""])
    lines.extend(["## Method coverage across all assignments", "",
                  "| Method | Valid Micro tasks / 600 | Matched / scored positions | Matched positions allowing for all missing outcomes / 1,906 |",
                  "| --- | ---: | ---: | ---: |"])
    for arm in ARMS:
        entry = result["all"]["metrics"]["Micro"]["observed_by_method"][arm]
        low, high = entry["assigned_total_bounds"]
        lines.append(f"| {names[arm]} | {entry['tasks']}/600 | {entry['total']}/{entry['denominator']} | {low}–{high} |")
    physical = result["physical"]
    lines.extend(["", f"The release run recorded {physical['total']:,} new physical requests and {physical['tokens']:,} reported tokens. "
                  "Physical counts include generation, grading and retries. Exact archive reuse incurs no additional request. "
                  "Each field retains its own missing outcomes. [Outcome counts and request ledger summary](RESULT.json)",
                  "", "Run `python3 settle.py` here to recompute the tables from the anonymous task-level scores.", ""])
    return "\n".join(lines)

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
    (HERE/"READOUT.md").write_text(readout(stats))

if __name__=="__main__":
    if len(sys.argv)==2:
        from_private(Path(sys.argv[1]).resolve())
    observed=aggregate(read(HERE/"ANONYMOUS.json"))
    recorded=read(HERE/"RESULT.json")
    assert all(v==recorded[k] for k,v in observed.items())
    for scope,v in observed.items():
        f=v["metrics"]["Micro"]
        print(scope,f["tasks"],f["denominator"],f["totals"])
