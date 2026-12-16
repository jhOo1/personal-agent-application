"""Canonical punctuation recovery only after all exact validators have failed."""
from argparse import ArgumentParser
from unittest.mock import patch
import json
import note_run as r
from paired_jobs import ask, PLAN_ATTEMPTS

strict=r.r.validated


def recover(s,x):
    if x in s:
        return x
    table=str.maketrans("’‘“”–—‑","''\"\"---")
    src=s.translate(table)
    target=x.translate(table)
    if not target or src.count(target)!=1:
        raise ValueError("No unique match")
    i=src.index(target)
    return s[i:i+len(x)]


def extra(c,key,stage,req,parse):
    if stage!="Plan":
        return strict(c,key,stage,req,parse)
    try:
        return strict(c,key,stage,req,parse)
    except ValueError:
        pass
    q=json.loads(req["messages"][1]["content"])
    for i in range(PLAN_ATTEMPTS):
        raw=ask(c,key+"/"+str(i),stage,req)
        try:
            d=r.m.parse(raw)
            d["fact"]=recover(q["record"],d["fact"])
            for p in ("A","B"):
                d[p]["anchor"]=recover(q["request"],d[p]["anchor"])
                d[p]["issue"]=recover(q["draft"][p],d[p]["issue"])
            return parse(json.dumps(d))
        except (KeyError,TypeError,ValueError):
            continue
    # No verified edit when no anchor can be recovered.
    return dict(A=dict(kind="voice",anchor="",issue=""),B=dict(kind="voice",anchor="",issue=""),
                fact="",invalid=True)


if __name__=="__main__":
    p=r.r.options(ArgumentParser(description=__doc__))
    p.add_argument("phase",choices=("pilot","confirm"))
    p.add_argument("--only",choices=("plan",))
    p.add_argument("--save",type=r.Path)
    with patch.object(r.r,"validated",extra):
        r.execute(p.parse_args(),r.main)
