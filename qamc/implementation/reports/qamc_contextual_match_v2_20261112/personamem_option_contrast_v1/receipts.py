"""Distinguish registered work, observed starts, known receipts and shared wire costs."""
import json
import sqlite3
from collections import Counter
from statistics import median
from pathlib import Path

HERE=Path(__file__).resolve().parent
RUN=HERE.parents[2]/"runs"/HERE.parent.name
NAME="personamem_option_contrast_v1"


def read(path):
    return json.loads(path.read_bytes())


def audit():
    stages=[RUN/NAME/"Actor",RUN/(NAME+"_top24_run")/"Actor"]
    if (HERE/"SEMANTIC_RESULTS.json").exists():
        stages += [RUN/"personamem_semantic_choice_v1"/a for a in ("Select","Actor")]
    bank={}
    records={}
    for p in stages:
        ms=[read(f) for f in p.glob("visible/*/record.json")]
        for m in ms:
            if m["status"]=="OK":
                bank[m["request_sha256"]]=m
        with sqlite3.connect(f"{(p/'samples.sqlite').as_uri()}?mode=ro",uri=True) as db:
            count=dict(db.execute("select status,count(*) from samples group by status"))
        records[p.parent.name+"/"+p.name]=dict(registered=count,visible=Counter(m["status"] for m in ms),
               tokens=sum((m.get("usage") or {}).get("total_tokens",0) for m in ms),
               unknown_usage_visible=sum((m.get("usage") or {}).get("total_tokens") is None for m in ms))
    freeze=read(RUN/(NAME+"_top24_run")/"private/FREEZE.json")
    output={}
    for a in next(iter(freeze["assignments"].values())):
        matches=[bank[r[a]] for r in freeze["assignments"].values() if r[a] in bank]
        vals=[m["usage"]["prompt_tokens"] for m in matches if (m.get("usage")or {}).get("prompt_tokens") is not None]
        output[a]=dict(observed=len(vals),median_input_tokens=median(vals) if vals else None)
    return dict(physical_stages=records,successful_matched_inputs=output)


if __name__=="__main__":
    d=audit()
    (HERE/"ACCOUNTING.json").write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
    print(d)
