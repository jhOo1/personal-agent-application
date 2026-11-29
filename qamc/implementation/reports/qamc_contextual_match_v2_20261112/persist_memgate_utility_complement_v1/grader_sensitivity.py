"""Identify which paired external wins survive either adapted strict-use grader."""
import json
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(relative):
    return json.loads((HERE/relative).read_text())


def deltas(rating, control):
    possible = lambda x: (0, 1) if x is None else (int(x == 3),)
    return {a-b for a,b in product(possible(rating),possible(control))}


def main():
    deployed=read("../persist_query_requested_open_v1/SUMMARY.json")["utility_changed"]
    first=read("../persist_memgate_utility_replication_v1/SUMMARY.json")["rows"]
    second=read("SUMMARY.json")["rows"]
    assert first.keys().isdisjoint(second)
    records=first|second
    assert len(records)==18 and len(set(deployed))==13 and set(deployed)<=records.keys()
    out={}
    for method in ("SELECTED","BREADTH","FULL"):
        counts=Counter()
        lo=hi=0
        outcomes={}
        robust_wins=[]
        for u,r in sorted(records.items()):
            endpoint=("FULL" if u in deployed else "SELECTED") if method=="BREADTH" else method
            choices={j:sorted(deltas(r["controls"][endpoint][j],r["external_fresh"][j])) for j in ("GPT","Qwen")}
            allowed=set(choices["GPT"])|set(choices["Qwen"])
            signature="/".join(map(str,sorted(allowed)))
            counts[signature]+=1
            lo+=min(allowed)
            hi+=max(allowed)
            if allowed=={1}:robust_wins.append(u)
            outcomes[u]=choices
        out[method]=dict(net_range=[lo,hi],allowed_pair_differences=counts,both_graders_win=robust_wins,by_source=outcomes)
    return out


if __name__=="__main__":
    print(json.dumps(main(),indent=2))
