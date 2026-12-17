"""Replay the DeepSeek direct controls locally and attribute each use to its task."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch
from ds_full_run import WRITER, roster
import rp_gate_run
from history_endpoints import PROMPT

NAME = "advice-endpoints-ds-v1"


def report(private):
    args,panel,_,_=roster(private)
    from paired_jobs import ask,b,wire,local_client
    journal=local_client(args.out)
    assert journal.api is None
    b.fill.ACTIVE=WRITER
    reader=rp_gate_run.read
    client=rp_gate_run.Checked(journal,WRITER)
    out={}
    for arm in ("No history","All records"):
        totals=Counter()
        unique=set()
        def collect(path):
            rec=reader(path)
            if rec.get("answer"):
                assert rec["stage"]=="Writer" and rec["model"]==WRITER
                t=rec["usage"]
                assert t["total_tokens"]==t["prompt_tokens"]+t["completion_tokens"]
                totals.update(calls=1,receipts=1,input=t["prompt_tokens"],
                              output=t["completion_tokens"],tokens=t["total_tokens"])
            return rec
        with patch.object(rp_gate_run,"read",collect):
            for t,h,_ in panel.values():
                packet=wire(PROMPT,dict(assignment=t,records=h if arm=="All records" else []),8192)
                key=b.fill.sha(packet)
                unique.add(key)
                ans=ask(client,NAME+"/write/"+key,"Writer",packet)
                assert ans==reader(args.out/(NAME+"-write")/(key+".json"))["text"]
        assert len(unique)==(185 if arm=="No history" else 598)
        assert totals["calls"]>=600
        out[arm]=dict(n=len(panel),**totals)
    print(out)
    return out


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    p.add_argument("--save",action="store_true")
    opt=p.parse_args()
    values=report(opt.private)
    if opt.save:
        Path(__file__).with_suffix(".json").write_text(json.dumps(values,indent=2)+"\n",encoding="utf8")
