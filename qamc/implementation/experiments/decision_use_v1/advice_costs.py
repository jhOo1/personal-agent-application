"""Replay returned Qwen generation calls, matching the full RPEval packet set.

One receipt per returned model response, including invalid formats and repeated
logical uses. Do not count rescoring, truncation, or offline replay helpers.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from ds_full_run import roster
from ds_writer_inputs import read
from choice_density import PROMPT
from history_endpoints import NAME as DIRECT
from rp_gate_run import NAME as RP, QWEN
import rp_gate_inputs as gates


def inspect(private):
    args, panel, views, _ = roster(private)
    import paired_jobs as jobs
    import light_grading as lg
    import ds_writer_inputs as ds
    import ma_transfer_inputs as mai
    import ma_transfer_run as ma
    import runtime_core as core
    from support_results import load
    from proposals.qamc_rpreasoner_paper.fusion import rankings
    sha = jobs.b.fill.sha
    assert jobs.b.fill.ACTIVE == QWEN
    journal = jobs.local_client(args.out)
    assert journal.api is None
    stats, stages = defaultdict(Counter), defaultdict(Counter)

    def add(m, r):
        assert r["answer"] and r["model"]==QWEN and not r.get("error")
        t = r["usage"]
        assert t["total_tokens"]==t["prompt_tokens"]+t["completion_tokens"]
        stats[m].update(calls=1, receipts=1, input=t["prompt_tokens"],
                        output=t["completion_tokens"], tokens=t["total_tokens"])
        stages[m][r["stage"]]+=1

    class CounterClient:
        api = None

        def __init__(self, base, arm=None):
            self.base,self.arm,self.entries=base,arm,{}

        def ask(self,slot,stage,wire):
            key=mai.wire_key(sha,QWEN,slot,wire)
            if key not in self.entries:
                answer=self.base.ask(slot,stage,wire)
                for i in range(4):
                    item=read(self.base.cache/f"{key}-{i}.json")
                    if item.get("answer"):
                        assert item["answer"]==answer and item["slot"]==slot
                        if self.arm:
                            add(self.arm,item)
                        self.entries[key]=item
                        break
            return self.entries[key]["answer"]

    # Keep the fixed prompt for both history extremes. Charge all 600 uses.
    for k,(t,h,_) in panel.items():
        for arm,records in [("No history",[]),("All records",h)]:
            packet=jobs.wire(PROMPT,dict(assignment=t,records=records),8192)
            key=sha(packet)
            ans=jobs.ask(CounterClient(journal,arm),DIRECT+"/write/"+key,"Writer",packet)
            assert ans==read(args.out/(DIRECT+"-write")/(key+".json"))["text"]
    print("Direct controls",dict(stats),flush=True)

    # Replay terminal and controller calls from the strongest-system comparison.
    expected=ds.qamc(args,panel)
    u=lg.old
    chosen=load("selected_direct")["rows"]
    modules = dict(exception=u.second, frontier=u.second.prior, completion=u.completion,
                   advice_retest=u.run.parent)
    captured={}
    for item in lg.summary.recover()[0]:
        k=item["label"]
        t,h,_=panel[k]
        module=modules[item["wave"]]
        reader=CounterClient(journal)
        initial,_=u.run.advice.control(module.Fresh(reader),k,t,h)
        captured[k]=list(reader.entries.values())
        if item["wave"]=="advice_retest":
            client=CounterClient(journal,"QAMC")
            wire=u.run.policy.request(u.run.Scope(client,client),k,t,h,u.run.policy.Incumbent())
            assert wire==expected[k][1]
            src=read(args.out/u.run.NAME/(k+".json"))
            if src["origin"]=="new":
                text=u.retry_writer(client,u.run.NAME+"/"+k+"/writer","Write-exclusion",wire)
            else:
                text=u.run.ask(u.run.parent.Fresh(client),k+"/writer","Write-exclusion",wire)
        else:
            for rec in captured[k]:
                add("QAMC",rec)
            text=initial
            if k in chosen:
                text=u.retry_writer(CounterClient(journal,"QAMC"),lg.light.NAME+"/write/"+k,
                                    "Write-exclusion",expected[k][1])
        assert text==expected[k][2]
    assert len(captured)==600
    print("QAMC",stages["QAMC"],flush=True)

    # The generation part of the historical Des2Gen replay uses its own zip reader.
    class Archive(ZipFile):
        def read(self, name, *a, **kw):
            buf=super().read(name,*a,**kw)
            if name.startswith("calls/"):
                rec=json.loads(buf)
                if rec.get("answer"):
                    add("Des2Gen",rec)
            return buf
    local=jobs.local_client
    with patch.object(ds,"ZipFile",Archive), patch.object(jobs,"local_client",lambda p:CounterClient(local(p),"Des2Gen")):
        assert len(ds.des2gen(private,args,views))==600
    print("Des2Gen",stages["Des2Gen"],flush=True)

    # Only the generation half of the verified MemAdapter replay is relevant.
    def cost_receipt(fetch,fill,model,slot,stage,req):
        def counted(name):
            rec=fetch(name)
            if stage in ("MemInduction","MemReflection","MemGeneration") and rec.get("answer"):
                add("MemAdapter",rec)
            return rec
        return original(counted,fill,model,slot,stage,req)
    original=mai.receipt
    with patch.object(mai,"receipt",cost_receipt):
        p=mai.prepare(private)
    class FinishedQwen(Exception):
        pass
    def generation(p,part,model,inputs,callback):
        if part=="ds":
            raise FinishedQwen()
        assert part=="qwen" and model==QWEN
        return verified(p,part,model,inputs,callback)
    verified=ma.verified_stage
    with patch.object(ma,"receipt",cost_receipt), patch.object(ma,"verified_stage",generation):
        try:
            ma.run(p,SimpleNamespace(live=False,replay=True,primary_only=True,ready_ds=False))
        except FinishedQwen:
            pass
    assert stages["MemAdapter"]["MemGeneration"]==600
    print("MemAdapter",stages["MemAdapter"],flush=True)

    # Retrieve each actual prior and both terminal packets. MemGate uses local weights.
    prepared=gates.prepare(private)
    for k,(t,h,_) in panel.items():
        before=stats['RP-Reasoner'].copy(),stages['RP-Reasoner'].copy()
        votes=dict(prepared.existing[k])
        for v,wire in gates.requests(t,h).items():
            if v in votes:
                for rec in captured[k]:
                    if rec["stage"]==v:
                        add("RP-Reasoner",rec)
                        if rec["answer"]==votes[v]:
                            break
                else:
                    raise AssertionError("Unmatched prior")
            else:
                def valid(raw):
                    rankings(core.public(t,h),core.parse_object(raw))
                    return raw
                votes[v]=jobs.validated(CounterClient(journal,"RP-Reasoner"),RP+"/vote/"+sha(wire),
                                        "RPR_"+v,wire,valid)
        # The released filter is local. Each retained record additionally carries
        # its fused intent from the two ranking prompts in the Figure 17 writer.
        if prepared.keep[k]:
            delta=stats['RP-Reasoner']-before[0]
            assert delta['calls']>=2
            stats['MemGate'].update(delta)
            stages['MemGate'].update(stages['RP-Reasoner']-before[1])
        wires=gates.packets(t,h,votes,prepared.keep[k],prepared.subset)
        for arm,wire in wires.items():
            if prepared.written[k][0]==wire:
                last=captured[k][-1]
                assert last["answer"]==prepared.written[k][1]
                add(arm,last)
            else:
                key=k+"_"+arm
                ans=jobs.ask(CounterClient(journal,arm),RP+"/write/"+key,"Actor",wire)
                assert ans==read(args.out/(RP+"-write-"+QWEN)/(key+".json"))["text"]
    for m,d in stats.items():
        d["n"]=len(panel)
        print(m,d["calls"],d["tokens"],dict(stages[m]),flush=True)
        assert d["calls"]==sum(stages[m].values())>=600
    assert len(stats)==7
    return dict(totals=dict(stats),stages=dict(stages))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    p.add_argument("--save",action="store_true")
    opt=p.parse_args()
    data=inspect(opt.private.resolve())
    if opt.save:
        Path(__file__).with_suffix(".json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
