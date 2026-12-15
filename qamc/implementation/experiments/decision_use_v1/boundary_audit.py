"""Replay original review permissions and count sources that cross an evidence boundary."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

import participant_run as stage
import participant_results as previous
from paired_jobs import b,wire,local_client
from qamc import revision_boundary as policy
from confirmation_results import require
from support_results import load

stage_a = stage.source.prior
rev = stage_a.rev
LOCK = b.fill.sha([stage.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (policy.__file__,__file__)]])


def recover(args):
    cases,original,_=stage_a.prepare(args)
    cache=local_client(args.out)
    waves={"discovery":previous.old.rev.discovery(),"fresh":load("revision")["rows"],
           "fixed":load("anchored")["rows"]}
    counts={}
    def check(w,k,source,links):
        _,v,_,_,_ = cases[k]
        audit=policy.scope.audit(v,links)
        require(all(source[f]==val for f,val in audit.items()) and source["edit"],
                "Changed review selection")
        counts[w+"_"+k]=len(policy.extra_sources(v,links))
    for w,rows in waves.items():
        for k,row in rows.items():
            if row["edit"]:
                prompt,v=cases[k][:2]
                c=(stage_a.FixedDraft(cache,k,original[k][0],wire(prompt,v,8192))
                   if w=="fixed" else cache)
                info,draft,links=rev.check(c,k,cases[k],replay=w=="discovery")
                require(all(row[f]==val for f,val in info.items()),"Changed audit")
                check(w,k,row,links)
    for k,row in load("participant")["rows"].items():
        for arm,d in row["decisions"].items():
            if d["edit"]:
                v,h=cases[k][1:3]
                links=stage.read(cache,stage.NAME+"/"+k,v,h,original[k][0],arm)
                check(arm,k,d,links)
    return dict(version=LOCK,counts=counts)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("root","out","assets"):
        p.add_argument(k,type=Path)
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    ledger=recover(args)
    if args.save:
        b.fill.save(args.save,ledger)
    else:
        require(ledger==load("boundary"),"Unexpected source counts")
    print(LOCK,len(ledger["counts"]))
