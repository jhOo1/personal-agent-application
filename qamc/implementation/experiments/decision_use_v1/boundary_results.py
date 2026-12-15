"""Post hoc request-level comparison across previous reader and writer draws."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import participant_results as previous
from confirmation_results import require,passed,TRACKS
from qamc import revision_boundary as policy
from support_results import load

LOCK = "4c9748ee7bb8a65d0e26c9e6cc5c78dd4ee83ae54fe580acdf7170c64159bc91"


def reconstruct():
    prior=previous.old
    waves={"discovery":prior.rev.discovery(),"fresh":prior.rev.check(load("revision")),
           "fixed":{k:prior.fixed.check(r) for k,r in load("anchored")["rows"].items()}}
    active=load("participant")
    previous.reconstruct(active)
    for arm in previous.READERS:
        batch={}
        for k,r in active["rows"].items():
            grades=r["scores"]
            bundle=grades[arm]
            # Only the linked answer and its draft enter this comparison.
            batch[k]=dict(r["decisions"][arm],scores=dict(draft=grades["draft"],linked=bundle))
        waves[arm]=batch
    return waves


def report(data):
    require(set(data)=={"version","counts"} and data["version"]==LOCK,"Changed audit")
    counts=data["counts"]
    waves=reconstruct()
    require(set(counts)=={w+"_"+k for w,rows in waves.items() for k,d in rows.items()
                          if d["edit"]},"Incomplete decision set")
    out={}
    for w,rows in waves.items():
        t,_,_,p,_=previous.old.rev.panels(rows)
        trials={a:p[a] for a in ("draft","linked")}
        trials["bounded"]={i:list(v) for i,v in trials["linked"].items()}
        trials["skip_limit"]={i:list(v) for i,v in trials["linked"].items()}
        trials["only_limit"]={i:list(v) for i,v in trials["linked"].items()}
        prevented=[]
        for k,r in rows.items():
            if not r["edit"]:
                continue
            i,j=map(int,k.split("-"))
            n=counts[w+"_"+k]
            require(type(n) is int and 0<=n<=r["selected"] and (not r["missing"] or n>0)
                    and (not r["closed"] or n==r["selected"]),"Improper record count")
            if not policy.permit(r,n):
                trials["bounded"][i][j]=p["draft"][i][j]
                prevented.append(k)
            a="skip_limit" if r["unmet"] else "only_limit"
            trials[a][i][j]=p["draft"][i][j]
        hits={a:{i for i in t if passed(t[i],v[i])} for a,v in trials.items()}
        out[w]=dict(counts={a:[sum(t[i]==tag for i in group) for tag in TRACKS]
                             for a,group in hits.items()},
                    edits=sum(d["edit"] for d in rows.values()),declined=sorted(prevented),
                    against={a:dict(gains=sorted(hits["bounded"]-hits[a]),
                                    losses=sorted(hits[a]-hits["bounded"]))
                             for a in ("draft","linked","skip_limit")})
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"boundary.json")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    stats=report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("boundary_stats"),"Changed result")
    for w,v in stats.items():
        print(w,v["counts"],len(v["declined"]),v["against"]["draft"])
