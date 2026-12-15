"""Measure reader decisions on the same fixed drafts and later changes on whole tasks."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import anchored_results as revision
from confirmation_results import passed, require, TRACKS, SEED, DRAWS
from support_results import load

LOCK = "c4edf9abc5b4f356682aba0fc2b7b999df6dbcdcf287943c5ae2b5c2423ee689"
KEYS = dict(interpretation="5a19bd9678efa145ec0a895c835796e1bac9697cba6427ea589ce457d8f37803",
            measurement="5970545c3413bf99b3bcbf0727b0f46fecdd9c3cc8c4baaa5a968d5c2cc30d0b")
ARMS = ("draft","public","private","either","both")


def check(r):
    require(set(r)=={"flags","changed","before","after"} and type(r["changed"]) is bool and
            set(r["flags"])=={"public","private"} and all(v is None or type(v) is bool
            for v in r["flags"].values()),"Invalid review flags")
    public,private = (r["flags"][a] is True for a in ARMS[1:3])
    require(all(type(r[k]) is int and r[k] in range(1,6) for k in ("before","after")) and
            (not r["changed"] or private or public) and
            (r["before"]==r["after"] or r["changed"]),"Invalid revision")
    return dict(draft=False,public=public,private=private,either=private or public,both=private and public)


def recover(data):
    require(set(data)=={"version","topic","rows"} and data["version"]==LOCK and
            data["topic"] in KEYS,"Different policy")
    rows,topic = data["rows"],data["topic"]
    require(sha256(json.dumps(sorted(rows),separators=(",",":")).encode()).hexdigest()==KEYS[topic]
            and set(rows)=={k for k,x in load("independent")["rows"].items() if x["test"]==topic},
            "Slot drift")
    return rows


def report(panels,intervals=True):
    fixed = load("anchored")
    tracks,groups,_,initial,_,_ = revision.recover(fixed)
    record,observed,flow = {},{},Counter()
    before = initial["draft"]
    for data in panels:
        new = recover(data)
        require(not record.keys() & new.keys(),"Duplicate cases")
        record.update(new)
        for k in new:
            i=int(k.split("-")[0])
            require(observed.setdefault(i,data["topic"])==data["topic"],"Split task")
    by_arm = {a:{i:list(v) for i,v in before.items()} for a in ARMS}
    both = {i:list(v) for i,v in initial["linked"].items()}
    for k,row in record.items():
        i,slot = map(int,k.split("-"))
        require(tracks[i] in TRACKS[:2] and before[i][slot]==row["before"],"Changed draft")
        active = check(row)
        for a,new in active.items():
            if new:
                by_arm[a][i][slot] = row["after"]
                flow["active_"+a] += 1
                flow["changed_"+a] += int(row["changed"])
                flow["gained_"+a] += int(row["before"]>=3>row["after"])
                flow["lost_"+a] += int(row["before"]<3<=row["after"])
        for a,v in row["flags"].items():
            flow["invalid_"+a] += int(v is None)
        if active["private"]:
            if fixed["rows"].get(k,{}).get("edit"):
                flow["priority_personal"] += 1
            else:
                both[i][slot] = row["after"]
    hits = {a:{i:int(passed(tracks[i],v)) for i,v in panel.items()} for a,panel in
            {**by_arm,"combined":both}.items()}
    counts = {a:[sum(h[i] for i,t in tracks.items() if t==tr) for tr in TRACKS] for a,h in hits.items()}
    require(counts["draft"]==[200,179,93],"Archive changed")
    changes = {}
    for a,b in (("private","draft"),("private","public"),("public","draft"),
                ("either","draft"),("both","draft")):
        d = revision.original.independent_results.contrasts(
            tracks,groups,hits,observed,a,b,intervals and a in ("public","private"))
        d.update(gained=sorted(i for i in observed if hits[a][i]>hits[b][i]),
                 lost=sorted(i for i in observed if hits[a][i]<hits[b][i]))
        changes[a+"_"+b]=d
    def better(arm):
        return all(x>=y+(j==1) for j,(x,y) in enumerate(zip(counts["private"],counts[arm],strict=True)))
    return dict(counts=counts,criteria=better("draft") and better("public"),
                mean_positive=changes["private_draft"]["ci"]["mean"][0]>0 if intervals else None,
                changes=changes,tasks=len(observed),positions=len(record),flow=dict(flow),
                topic=sorted(x["topic"] for x in panels),seed=SEED,draws=DRAWS if intervals else 0)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="*")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    panels = ([json.loads(f.read_bytes()) for f in args.ledger] if args.ledger else
              [load("judgment_"+k) for k in KEYS])
    result = report(panels)
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        name = "judgment" if len(panels)>1 else "judgment_"+panels[0]["topic"]
        require(result==load(name+"_stats"),"Different effect")
    print(result["counts"],result["flow"],result["criteria"])
