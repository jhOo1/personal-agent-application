"""Verify the exact source additions in both_use, replaying only cached requests."""
import json
from collections import Counter
from pathlib import Path
from argparse import ArgumentParser
from switch_cases import construct


def trace(priv):
    def jr(path):
        return json.loads(path.read_bytes())
    import ds_full_run as full
    from switch_eval import NAME
    from support_replay import variants,visible
    from unittest.mock import patch
    from rp_gate_run import Checked,QWEN
    args,*_=full.roster(priv)
    import advice,unified
    from paired_jobs import b,local_client
    base=b.fill.entry_render.base_generate.__globals__
    routing=base["incumbent"].__globals__
    original=routing["exclusion_writer"]
    journal=local_client(args.out)
    assert journal.api is None
    client=Checked(journal,QWEN)
    panel=construct(Path(__file__).resolve().parent)
    obs={}
    sources={}
    def observe(packet,i,j):
        rec.update(before=packet,IPE=i,MLE=j)
        return original(packet,i,j)
    class Gen:
        rank=None
        def ask(self,slot,kind,req):
            if kind in ("Writer","Write-exclusion"):
                rec["wire"]=req
            return client.ask(NAME+"/"+k+"/"+slot,kind,req)
    for k,(task,h,ref) in panel.items():
        result=jr(args.out/(NAME+"-write")/(k+".json"))
        rec={}
        with patch.dict(routing,{"exclusion_writer":observe}):
            main=full.qamc(Gen(),k,task,h)
        assert main["text"]==result["texts"][0]
        # Decode the delivered writer input before consulting any intended roles.
        packet=rec["wire"]
        content=packet["messages"][-1]["content"]
        action=main.get("action",main["route"])
        if action=="general":
            evidence=[e for d in json.loads(content)["decisions"] for e in d["evidence"]]
            assert all(e["evidence"].strip() for e in evidence)
            kept={e["source"] for e in evidence}
        elif action=="SPECIALIST_COMPACT":
            kept=visible(packet)
            assert {r["text"] for r in json.loads(content)["history"]}=={
                r["text"] for r in h if r["memory_id"] in kept}
        else:
            assert action in ("NATIVE_OPEN","NATIVE_EMPTY","SHARED_EMPTY")
            kept={r["memory_id"] for r in h if r["text"] in content}
            assert len(kept)==(4 if action=="NATIVE_OPEN" else 0)
        assert kept<={r["memory_id"] for r in h}
        sources[k]=[action,sorted(kept)]
        if not result["changed"]:
            assert result["texts"][0]==result["texts"][1]
            continue
        rec["before"]=base["adapt"](task["query"],rec["before"])
        alternative=variants(rec["wire"],rec,routing["narrow_writer"])["both_use"]
        assert ["Writer",b.fill.sha(alternative),b.fill.sha(result["texts"][1])] in result["calls"]
        assert h[ref["intent_type"].index("C")]["memory_id"] in visible(rec["wire"])
        ids=visible(alternative)-visible(rec["wire"])
        obs[k]=[[a,rec["IPE"][m["memory_id"]][0],rec["MLE"][m["memory_id"]][0]] for m,a in zip(h,ref["intent_type"]) if m["memory_id"] in ids]
    return obs,sources


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("private",type=Path)
    p.add_argument("--export",action="store_true")
    args=p.parse_args()
    results,sources=trace(args.private)
    print("Restored roles",len(results),Counter(tuple(a) for v in results.values() for a in v))
    if args.export:
        Path(__file__).with_name("switch_sources.json").write_text(json.dumps(sources,sort_keys=True)+"\n",encoding="utf8")
        Path(__file__).with_suffix(".json").write_text(json.dumps(results,sort_keys=True)+"\n",encoding="utf8")
