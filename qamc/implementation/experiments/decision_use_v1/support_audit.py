"""Link assessed role orders to the actual final writer inputs, without model calls."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import sys
import ds_full_run as full
import held_mixed as hm
from rp_gate_run import QWEN,Checked


def trace(private):
    args,prior,_,_=full.roster(private)
    import advice, unified
    import light_grading as lg
    from paired_jobs import b,local_client
    import runtime_core as core
    journal=local_client(args.out)
    assert journal.api is None
    before=b.fill.entry_render.base_generate.__globals__["incumbent"].__globals__
    original=before["exclusion_writer"]
    results={}
    wires={}
    def capture(method,k,t,h,row,client,expected):
        rec={}
        def inspect(wire,i,j):
            rec["before"]=wire
            return original(wire,i,j)
        class Watch:
            def ask(self,slot,stage,wire):
                val=client.ask(slot,stage,wire)
                if stage in ("IPE","MLE"):
                    try:
                        rec[stage]=core.rankings(core.public(t,h),core.parse_object(val))
                    except (ValueError,TypeError,KeyError):
                        pass
                if stage=="Writer":
                    rec["wire"]=wire
                return val
        with patch.dict(before,{"exclusion_writer":inspect}):
            text,meta=advice.control(Watch(),k,t,h)
        assert (b.fill.sha(text) if method=='release' else text)==expected
        def ids(req):
            return {s["memory_id"] for s in json.loads(req["messages"][-1]["content"])["history"]}
        req=rec["wire"]
        compact=req["messages"][-1]["content"].startswith("{")
        if compact:
            now=ids(req)
            prev=ids(rec.get("before",req))
        else:
            now=prev={x["memory_id"] for x in h} if meta["action"]=="NATIVE_OPEN" else set()
        assert now<=prev
        obs=[]
        for code,r in zip(row["intent_type"],h,strict=True):
            key=r["memory_id"]
            i,j=[rec.get(label,{}).get(key,"-") for label in ("IPE","MLE")]
            obs.append([code,i,j,int(key in prev),int(key in now)])
        results.setdefault(method,[]).append([k,meta["action"],obs])
        wires[method,k]=(t,h,req,rec)
    new=hm.panel_of(args.assets/"rp.zip")
    reader=Checked(journal,QWEN)
    class Frozen:
        def ask(self,slot,stage,req):
            return reader.ask(hm.NAME+"/"+k+"/"+slot,stage,req)
    for k,(t,h,row) in new.items():
        stored=json.loads((args.out/(hm.NAME+"-write")/(k+".json")).read_bytes())
        if stored["route"]=="original":
            capture("fresh",k,t,h,row,Frozen(),stored["texts"][0])
    u=lg.old
    modules=dict(exception=u.second,frontier=u.second.prior,completion=u.completion,advice_retest=u.run.parent)
    for r in lg.summary.recover()[0]:
        k=r["label"]
        t,h,row=prior[k]
        if len(h)<2 or unified.branch(t,h)=="compile":
            continue
        module=modules[r["wave"]]
        answers=json.loads((args.out/module.NAME/(k+".json")).read_bytes())["answers"]
        capture("release",k,t,h,row,module.Fresh(journal),answers[0] if isinstance(answers,list) else answers["v41"])
    for name,rows in results.items():
        print(name,len(rows),Counter(a for _,a,_ in rows),flush=True)
        print("available before/after",Counter((c,p,v) for k,a,obs in rows for c,i,j,p,v in obs if c!="A"),flush=True)
        print("dropped by projection",Counter((c,i[0]+j[0]) for k,a,obs in rows for c,i,j,p,v in obs if p>v),flush=True)
    return results,wires


if __name__=="__main__":
    trace(Path(sys.argv[1]))
