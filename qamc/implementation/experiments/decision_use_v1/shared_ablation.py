"""Disable only the early shared-request decision in the frozen Qwen system.

Reuse already collected role rankings by identical prompt and reuse the
initial answer on identical terminal input. All changed answers are graded
under the original Qwen rubric. No label enters a generation decision.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json

import ds_writer_inputs as source
from ds_full_run import roster, qamc, FIELDS
from rp_gate_run import Checked, NAME as RP, QWEN

NAME="shared-scope-off-1"


def main():
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--live",action="store_true")
    mode.add_argument("--replay",action="store_true")
    opt=p.parse_args()
    args,panel,_,refs=roster(opt.private)
    args.live,args.replay,args.expected_slots=opt.live,opt.replay,5
    from paired_jobs import b,local_client,run_jobs
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    import note_run, unified, serve_shared_scope as scope
    assert b.fill.ACTIVE==QWEN
    sha=b.fill.sha
    baseline=source.qamc(args,panel)
    keys=sorted(panel)
    old=source.read(Path(__file__).with_name("two_writer_scores.json"))
    previous={k:r[-1][0] for k,r in zip(keys,old,strict=True)}
    eligible={}
    for pos,k in enumerate(keys):
        t,h,_=panel[k]
        if unified.branch(t,h) not in ("keep","reconsider"):
            continue
        if not scope.withdraw(t["query"],[s["text"] for s in h],True):
            continue
        assert old[pos][:2]==list(refs[k][:2])
        eligible[k]=sha([NAME,k,panel[k],baseline[k],previous[k]])
    assert len(eligible)==95 and sum(previous[k][1] for k in eligible)==83
    assert sha(eligible)=="9f251c91e25d4148cda3f117c696bfa22e070b41b8e4ef1f1016643a5d3bb797"
    print("Frozen",len(eligible),sha(eligible),flush=True)
    cached=Checked(local_client(args.out),QWEN)
    assert cached.client.api is None

    class Dispatch(note_run.Dispatch):
        def __init__(self, folder, *, rpm, per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12

        def load_stage(self,name,workers):
            super().load_stage(name,60)
            print("5 slots, 12 per key, 20 RPM, 60 workers",flush=True)
            return 60

    class Pending(Exception):
        pass

    def one(client,k):
        task,records,ref=panel[k]
        counts=Counter()
        class Reader:
            rank=None
            def ask(self,slot,stage,wire):
                if stage in ("MLE","IPE"):
                    # Both estimates were collected by the matched RP comparator.
                    token=RP+"/vote/"+sha(wire)
                    from paired_jobs import validated
                    import runtime_core as core
                    def valid(text):
                        core.rankings(core.public(task,records),core.parse_object(text))
                        return text
                    value=validated(cached,token,"RPR_"+stage,wire,valid)
                    if stage=="IPE":
                        self.rank=value
                    counts["prior"]+=1
                    return value
                if stage in ("Actor","Writer","Write-exclusion") and wire==baseline[k][1]:
                    counts["initial"]+=1
                    return baseline[k][2]
                if client is None:
                    raise Pending()
                counts["fetched"]+=1
                return Checked(client,QWEN).ask(NAME+"/"+k+"/"+slot,stage,wire)
        reader=Reader()
        output=qamc(reader,k,task,records)
        if output["text"]==baseline[k][2]:
            scores=previous[k]
        else:
            grades=grade_with_recovery(ref,output["text"],args.assets,reader)
            validate({"v41":grades,"candidate":grades},refs[k][1])
            scores=[grades[f] for f in FIELDS]
        return dict(output=output,counts=dict(counts),grades=scores)

    reused={}
    pending={}
    with patch.object(scope,"withdraw",lambda *a,**kw:False):
        for k in eligible:
            try:
                reused[k]=one(None,k)
            except Pending:
                pending[k]=eligible[k]
        print("Resolved offline",len(reused),"pending",len(pending),flush=True)
        with patch.object(b,"Dispatch",Dispatch):
            run_jobs(args,NAME,pending,one)
    if not opt.replay:
        return
    stats=[]
    for pos,k in enumerate(keys):
        if k not in eligible:
            continue
        r=reused[k] if k in reused else source.read(args.out/NAME/(k+".json"))
        stats.append([pos,refs[k][0],refs[k][1],previous[k],r["grades"],r["output"]["route"]])
    print("Correct with / without",sum(r[3][1] for r in stats),sum(r[4][1] for r in stats))
    assert len(stats)==95
    Path(__file__).with_suffix(".json").write_text(json.dumps(
        dict(fields=FIELDS,offline=len(reused),rows=stats),separators=(",",":"))+"\n",encoding="utf8")


if __name__=="__main__":
    main()
