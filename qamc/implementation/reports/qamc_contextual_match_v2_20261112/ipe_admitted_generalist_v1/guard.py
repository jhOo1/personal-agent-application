"""Replay one specific source-empty fallback without inspecting answers to choose paths."""
import argparse
from collections import Counter
import json

from replay import ARMS, FOLLOW, HERE, PRIVATE, READ, RUN, WIDE, freeze, sha, metrics, rpe_cells


def branch(admitted_choice, visible_sources):
    if admitted_choice=="G_SHORT" and not visible_sources:
        return "NATIVE"
    return admitted_choice


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","read"))
    act=p.parse_args().action
    original=READ(RUN/"private/FROZEN.json")
    if original!=freeze():
        raise ValueError("Original mapping changed")
    registration={"base":sha(original),"code":sha((HERE/"guard.py").read_bytes()),
                  "protocol":sha((HERE/"EMPTY_PACKET_PROTOCOL.md").read_bytes())}
    saved=RUN/"private/GUARD.json"
    if act=="freeze":
        from wide_development import ext
        ext.PROBE.freeze(saved,registration)
        print(sha(registration))
        return
    if registration!=READ(saved):
        raise ValueError("Guard changed")
    parent=READ(PRIVATE/"FROZEN.json")
    rows,cards,triggers={},[],set()
    scopes={"discovery":[],"follow_up":[]}
    for w,ids in parent["waves"].items():
        settled=WIDE/w/"private/SETTLED.json"
        if not w.startswith("development") or not settled.is_file():
            continue
        us=set(ids)&original["selected"].keys()
        rows.update({(r["uid"],r["method"]):r for r in READ(settled)["rows"] if r["uid"] in us})
        for u in sorted(us):
            c=parent["cards"][u]
            cards.append(c)
            scopes["follow_up" if w in FOLLOW else "discovery"].append(c)
            b=original["selected"][u]
            if branch(b,rows[u,ARMS[0]]["visible_ids"])!=b:
                triggers.add(u)
    out={}
    for frame in metrics.RPE_METRICS["TRACKS"]:
        cells=rpe_cells(cards,rows,frame)
        for c in cards:
            u=c["uid"]
            b=original["selected"][u]
            cells[u,"BASE"]=cells[u,b]
            cells[u,"GUARD"]=cells[u,"NATIVE"] if u in triggers else cells[u,b]
        for name,subset in scopes.items():
            for label,s in (("all",subset),("triggers",[c for c in subset if c["uid"] in triggers])):
                if s:
                    out[f"{frame}/{name}/{label}"]=metrics.common(s,cells,("BASE","GUARD","G_SHORT","NATIVE"))
    print(json.dumps({"trigger_counts":{k:sum(c["uid"] in triggers for c in s) for k,s in scopes.items()},
                      "results":out},indent=2))


if __name__=="__main__":
    main()
