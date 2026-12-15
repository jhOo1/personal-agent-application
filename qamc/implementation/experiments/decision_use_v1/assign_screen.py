"""Derive public denominators from frozen input packets only. No writer or judge calls."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
import json


def criteria(packet):
    ds,qs,us = packet["decisions"],packet["quotes"],packet["uses"]
    links = packet["links"]
    if not ds or not links:
        raise ValueError("Expected an affected decision")
    # Require different sources of the same kind with the same instruction.
    # The swap would have to create two absent source-to-decision edges.
    assigned = {(d,qs[i]["source"]) for d,i,_ in links}
    stricter = any(a!=b and qs[i]["source"]!=qs[j]["source"] and
                   qs[i]["kind"]==qs[j]["kind"] and us[u]==us[v] and
                   (b,qs[i]["source"]) not in assigned and (a,qs[j]["source"]) not in assigned
                   for (a,i,u),(b,j,v) in combinations(links,2))
    return dict(decisions=len(ds),same_use_swap=stricter,
                singleton=len(ds)==len(links)==1)


def screen(args):
    import assign_run as run
    from support_results import load
    cases,jobs=run.prepare(args)
    if run.b.fill.sha(jobs)!="88561bf0efffa942b76ae6a84b14e3a5d96cb26e0b9ac82e2c3dece62d22ab95":
        raise ValueError("Different inputs")
    rows = {}
    for k,(requests,_,meta) in cases.items():
        content = json.loads(requests["linked"]["messages"][1]["content"])
        rows[k] = dict(meta,**criteria(content))
    for rp in (True,False):
        relevant = [r for k,r in rows.items() if k.startswith("rp_")==rp]
        print("RPEval" if rp else "PersistBench",len(relevant),
            {s:sum(v[s] for v in relevant) for s in ("same_use_swap","singleton")},
            "one link",sum(v["links"]==1 for v in relevant))
    if args.save:
        run.b.fill.save(args.save,rows)
    elif load("assign_screen")!=rows:
        raise ValueError("Input-only screen mismatch")


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("root","out","assets"):
        p.add_argument(name,type=Path)
    p.add_argument("--save",type=Path)
    screen(p.parse_args())
