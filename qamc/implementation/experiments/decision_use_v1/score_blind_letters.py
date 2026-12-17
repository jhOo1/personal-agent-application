"""Join two offline human exports. Never impute an unanswered attribute.

Use the preassigned strata for population estimates only on complete forms.
The optional output is aggregate only. The raw joins stay outside the repo.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
from math import isclose


def read(path):
    return json.loads(path.read_bytes())


def joint(labels, applies):
    if len(labels) != 6 or len(applies) != 5:
        raise ValueError("Expected one completeness and five preference votes")
    if any(x not in ("", "1", "2", "3", "4", "5") for x in labels[:1]):
        raise ValueError("Invalid completeness")
    if any(x not in ("", "Follows", "Does not follow") for x in labels[1:]):
        raise ValueError("Invalid preference vote")
    if "" in labels:
        return None
    return int(labels[0]=="5" and [x=="Follows" for x in labels[1:]] == applies)


def agreement(values):
    n = sum(w for _,_,w in values)
    if not n:
        return None
    a = sum(x*w for x,_,w in values)/n
    b = sum(y*w for _,y,w in values)/n
    obs = sum(w for x,y,w in values if x==y)/n
    pe = a*b+(1-a)*(1-b)
    return dict(agreement=round(obs,5),kappa=None if isclose(pe,1) else round((obs-pe)/(1-pe),5))


def summarize(key, first, second):
    if len(key)!=332 or Counter(r["qwen"]!=r["ds"] for r in key.values())!={True:166,False:166}:
        raise ValueError("Unexpected form or sample")
    if not all(isclose(r["weight"], 1 if r["qwen"]!=r["ds"] else 614/166) for r in key.values()):
        raise ValueError("Changed sampling weights")
    rated={k:{j:r[j] for j in ("qwen","ds")} for k,r in key.items()}
    answered={}
    for name,raw in zip("AB",(first,second),strict=True):
        if raw["name"]!="qamc-human-"+name or not raw["votes"].keys()<=key.keys():
            raise ValueError("Unexpected ballot identifiers")
        answered[name]=0
        for k,v in raw["votes"].items():
            y=joint(v["labels"],key[k]["applies"])
            if y is not None:
                rated[k][name]=y
                answered[name]+=1
    pairs=[k for k,v in rated.items() if set("AB") <= v.keys()]
    out=dict(complete=answered,paired=len(pairs),unweighted_pair_agreement=agreement(
        [(rated[k]["A"],rated[k]["B"],1) for k in pairs]))
    if len(pairs)!=332:
        return out
    out["weighted_agreement"]={x+"-"+y:agreement(
        [(rated[k][x],rated[k][y],key[k]["weight"]) for k in pairs])
        for x,y in (("A","B"),("A","qwen"),("B","qwen"),("A","ds"),("B","ds"))}
    out["estimated_joint"]={}
    for arm,label in [("q","QAMC"),("d","Des2Gen")]:
        subset=[k for k in pairs if key[k]["key"].endswith("-"+arm)]
        out["estimated_joint"][label]={x:round(
            sum(rated[k][x]*key[k]["weight"] for k in subset)/
            sum(key[k]["weight"] for k in subset),5) for x in "AB"}
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("key","first","second"):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    if args.first.samefile(args.second):
        p.error("Provide two independent ballots")
    print(json.dumps(summarize(read(args.key),read(args.first),read(args.second)),indent=2))
