"""A short, separately named calibration pilot nested in the original blind sample.

Run with the blind-letters-01 directory. Without ballot paths, create only
two standalone blank forms. Supply both exported JSON paths to score them.
Use the same reader for a given A or B code in both rounds. Each response
is a single observation per reader and must not be pooled across rounds.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from score_blind_letters import read, joint, agreement


def order(seed, ids):
    return sorted(ids,key=lambda k:sha256(("calibration-48/"+seed+"/"+k).encode()).digest())


def sample(key):
    groups=defaultdict(list)
    for uid,row in key.items():
        arm=row["key"].rsplit("-",1)[-1]
        groups[arm,row["qwen"]!=row["ds"]].append(uid)
    counts={g:len(v) for g,v in groups.items()}
    if counts!={("q",True):96,("d",True):70,("q",False):89,("d",False):77}:
        raise ValueError("Expected the two original 390-letter populations and the frozen sample")
    weights={}
    for (arm,disagrees),ids in groups.items():
        # All disagreements were sampled. The other stratum was drawn
        # uniformly without replacement, so its second stage is uniform too.
        n=counts[arm,True]
        size=n if disagrees else 390-n
        weights.update({uid:size/12 for uid in order("draw",ids)[:12]})
    return weights


def build(folder,key):
    weights=sample(key)
    for reader in "AB":
        html=(folder/f"review-{reader}.html").read_text(encoding="utf8")
        before,rest=html.split("const cases=",1)
        payload,after=rest.split(",name='qamc-human-",1)
        rows={r["id"]:r for r in json.loads(payload)}
        assert set(rows)==set(key) and all(set(r)=={"id","task","response","preferences"} for r in rows.values())
        items=[rows[i] for i in order(reader,weights)]
        data=json.dumps(items,ensure_ascii=False).replace("<",r"\u003c")
        before=before.replace('max="332"','max="48"').replace("Letter review ·","48-letter pilot ·")
        short=before+"const cases="+data+",name='qamc-human-pilot-"+after
        assert short.count("<script>")==short.count("</script>")==1
        assert "qamc-human-pilot-"+reader in short and 'max="48"' in short
        destination=folder/f"pilot-{reader}.html"
        if destination.exists() and destination.read_text(encoding="utf8")!=short:
            raise ValueError("A different pilot already exists. No overwrite.")
        if not destination.exists():
            destination.write_text(short,encoding="utf8")
    print("Blank forms verified. No human scores inferred.")


def summarize(key,a,b):
    weights=sample(key)
    observed={}
    complete=Counter({"A":0,"B":0})
    for editor,data in zip("AB",(a,b),strict=True):
        if data["name"]!="qamc-human-pilot-"+editor or not data["votes"].keys()<=weights.keys():
            raise ValueError("Unknown pilot or item")
        for uid,v in data["votes"].items():
            value=joint(v["labels"],key[uid]["applies"])
            if value is not None:
                complete[editor]+=1
                observed[uid,editor]=value
    out={"sample":"exploratory calibration, 48 paired ratings","completed":dict(complete)}
    if list(complete.values())!=[48,48]:
        return out
    def label(uid,source):
        return observed[uid,source] if source in ("A","B") else key[uid][source]
    out["weighted_agreement"]={f"{x}-{y}":agreement([(label(uid,x),label(uid,y),w)
        for uid,w in weights.items()]) for x,y in (("A","B"),("A","qwen"),("B","qwen"),("A","ds"),("B","ds"))}
    out["on_disagreements"]={x:dict(matches_qwen=sum(observed[uid,x]==key[uid]["qwen"]
        for uid in weights if key[uid]["ds"]!=key[uid]["qwen"]),total=24) for x in "AB"}
    return out


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("ballots",nargs="*",type=Path)
    args=cli.parse_args()
    key=read(args.folder/"private-key.json")
    if not args.ballots:
        build(args.folder,key)
    elif len(args.ballots)==2 and not args.ballots[0].samefile(args.ballots[1]):
        print(json.dumps(summarize(key,*map(read,args.ballots)),indent=2))
    else:
        cli.error("Supply two distinct ballots for A and B")
