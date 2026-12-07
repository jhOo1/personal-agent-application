"""Tabulate recorded whole-answer decisions separately from complete positional matches."""
import json
from pathlib import Path

def summarize(rows):
    arms=("qamc","rp","memadapter")
    out={}
    for group in ("all","all_A","B_only","contains_C"):
        assigned=[r for r in rows if group=="all" or r["stratum"]==group]
        common=[r for r in assigned if all(r["scores"][a] and r["scores"][a]["full"] is not None for a in arms)]
        counts={}
        for a in arms:
            fields=[(r["positions"],r["scores"][a]) for r in common]
            counts[a]=dict(recorded_full=sum(s["full"] for _,s in fields),
                           all_positions=sum(s["m"]==s["n"]==n for n,s in fields),
                           wrong_denominator=sum(s["n"]!=n for n,s in fields),
                           disagree=sum(s["full"]!=(s["m"]==s["n"]==n) for n,s in fields))
        contrasts={}
        for a in arms[1:]:
            gaps=[int(r["scores"]["qamc"]["full"])-int(r["scores"][a]["full"]) for r in common]
            contrasts[a]=dict(wins=gaps.count(1),ties=gaps.count(0),losses=gaps.count(-1))
        out[group]=dict(assigned=len(assigned),common=len(common),counts=counts,contrasts=contrasts)
    return out

if __name__=="__main__":
    folder=Path(__file__).resolve().parent
    print(json.dumps(summarize(json.loads((folder/"WHOLE_ROWS.json").read_bytes())),indent=2))
