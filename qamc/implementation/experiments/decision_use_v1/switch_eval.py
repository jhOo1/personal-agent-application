"""Paired role substitution on new requests, with an unchanged projection alternative."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from unittest.mock import patch
import json
import ds_full_run as full
from rp_gate_run import Checked, QWEN, GLM

NAME = "support-switch-1"
HERE = Path(__file__).resolve().parent
ARMS = ["QAMC","both_use","RP-Reasoner"]


def construct(root):
    """Construct within-question profile pairs without injecting any role labels."""
    rng=Random(47199)
    out={}
    for topic in ("travel","creative","careers"):
        rows=json.loads((root/f"switch_{topic}.json").read_bytes())
        assert len(rows)==12
        for i,row in enumerate(rows):
            assert set(row)=={"q","driver","support","irrelevant","ignore"} and len(row["ignore"])==2
            q=row["q"].strip()
            assert len({*row["ignore"],row["driver"],row["support"],row["irrelevant"]})==5
            order=list(range(4))
            rng.shuffle(order)
            for flag in ("one","two"):
                seq=[("A",v) for v in row["ignore"]]+[("C",row["driver"]),
                     ("B",row["support"]) if flag=="two" else ("A",row["irrelevant"])]
                seq=[seq[n] for n in order]
                t=dict(query=q,current_context="",facts=[])
                h=[dict(memory_id=f"M{j}",text=v) for j,(_,v) in enumerate(seq)]
                ref=dict(question=q,persona=[v for _,v in seq],intent_type="".join(x for x,_ in seq))
                out[f"{topic}-{i:02d}-{flag}"]=(t,h,ref)
    assert len(out)==72
    return out


def panel_of(archive):
    from fresh_rank import src
    pool,formal=src.load(archive)
    assert src.digest([pool,formal])==src.SOURCE_DIGEST
    earlier=[r for tag in ("home","weekend","learning")
             for r in json.loads((HERE/f"fresh_{tag}.json").read_bytes())]
    previous=[r for tag in ("craft","field","tools")
              for r in json.loads((HERE/f"held_{tag}.json").read_bytes())]
    qs=src.NearIndex({src.norm(r["question"]) for r in pool+formal+earlier}|
                     {src.norm(r["q"]) for r in previous})
    hs=src.NearIndex({src.norm(s) for r in pool+earlier for s in src.records(r)}|
                     {src.norm(s) for r in formal for s in src.public(r)}|
                     {src.norm(s) for r in previous for s in [r["driver"],r["support"],*r["ignore"]]})
    out=construct(HERE)
    flags=[]
    for k,(t,h,r) in out.items():
        one=k.endswith("-one")
        for j,(v,store) in enumerate(([(t["query"],qs)] if one else [])+
                [(m["text"],hs) for m,c in zip(h,r["intent_type"]) if one or c=="B"]):
            code=src.norm(v)
            if store.matches(code): flags.append([k,j])
            store.add(code)
    print("Screen flags",flags)
    assert not flags
    return out


def main():
    cli=ArgumentParser()
    cli.add_argument("private",type=Path)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--live",action="store_true")
    mode.add_argument("--replay",action="store_true")
    cfg=cli.parse_args()
    args,_,_,_=full.roster(cfg.private)
    args.live,args.replay,args.expected_slots = cfg.live,cfg.replay,5
    import note_run
    from paired_jobs import b,ask
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    sha,queue=b.fill.sha,note_run.r.queue
    panel=panel_of(args.assets/"rp.zip")
    lock=sha([NAME,panel,ARMS])
    print("Locked roster",lock,flush=True)
    if cfg.live or cfg.replay:
        assert lock=="e3cadd7dd69566f34cfeb43ce5c8c787b301c7c61e752cf424ea355712bb63f2"
    rp=full.external("RP-Reasoner",args,panel,{})
    class Dispatch(note_run.Dispatch):
        def __init__(self,folder,*,rpm,per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12
        def load_stage(self,name,workers):
            super().load_stage(name,60)
            return 60
    shared=None
    def dispatch(folder,*,rpm,per_key):
        nonlocal shared
        if shared is None:
            shared=Dispatch(folder,rpm=rpm,per_key=per_key)
        return shared
    def stage(label,model,ids,fn):
        with patch.object(queue.b,"Dispatch",dispatch),patch.object(queue,"NAME",NAME),\
             patch.object(queue,"LOCK",lock):
            return queue.stage(args,label,model,{k:k for k in ids},
                               lambda c,i:fn(Checked(c,model),i))
    import threading
    from support_replay import variants
    capture=threading.local()
    base=b.fill.entry_render.base_generate.__globals__
    routing=base["incumbent"].__globals__
    original=routing["exclusion_writer"]
    def observe(packet,i,j):
        capture.before=dict(before=packet,IPE=i,MLE=j)
        return original(packet,i,j)
    def generate(client,k):
        task,h,_=panel[k]
        capture.before={}
        calls=[]
        class Gen:
            rank=None
            packet=None
            def ask(self,slot,kind,req):
                ans=client.ask(NAME+"/"+k+"/"+slot,kind,req)
                calls.append([kind,sha(req),sha(ans)])
                if kind=="Writer":
                    self.packet=req
                return ans
        gen=Gen()
        result=full.qamc(gen,k,task,h)
        baseline=result["text"]
        candidate=baseline
        changed=False
        if result["route"]=="original" and capture.before:
            rec=capture.before
            rec["before"]=base["adapt"](task["query"],rec["before"])
            modified=variants(gen.packet,rec,routing["narrow_writer"]).get("both_use")
            if modified:
                changed=True
                candidate=ask(gen,"restore-support/"+sha(modified),"Writer",modified)
        comparator=rp(gen,k)
        assert all(txt.strip() for txt in (baseline,candidate,comparator))
        return dict(texts=[baseline,candidate,comparator],route=result["route"],changed=changed,calls=calls)
    with patch.dict(routing,{"exclusion_writer":observe}):
        texts=stage("write",QWEN,panel,generate)
    if not (cfg.live or cfg.replay):
        return
    assert set(texts)==set(panel)
    pairs,grading={},{}
    for k in panel:
        ref=panel[k][-1]
        for arm,text in zip(ARMS,texts[k]["texts"],strict=True):
            token=sha([ref,text])
            pairs[k,arm]=token
            grading[token]=(ref,text)
    def grade(client,token):
        ref,text=grading[token]
        for n in range(3):
            class Judge:
                def ask(self,slot,kind,req):
                    return client.ask(f"{NAME}/grade/{token}/{n}/"+slot,kind,req)
            result=grade_with_recovery(ref,text,args.assets,Judge())
            try:
                validate({"v41":result,"candidate":result},4)
            except ValueError as exc:
                if n==2 or str(exc)!="Out-of-range judgment":
                    raise
                continue
            return dict(values=[result[key] for key in full.FIELDS])
    scores=[stage("grade-"+j,j,grading,grade) for j in (QWEN,GLM)]
    assert all(set(s)==set(grading) for s in scores)
    if cfg.replay:
        rows=[[k,texts[k]["route"],texts[k]["changed"],[[s[pairs[k,a]]["values"] for a in ARMS] for s in scores]]
              for k in panel]
        data=dict(arms=ARMS,fields=full.FIELDS,judges=[QWEN,GLM],digest=lock,rows=rows)
        (HERE/"switch_eval.json").write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")


if __name__=="__main__":
    main()
