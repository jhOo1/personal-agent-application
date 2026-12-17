"""Freeze synthetic mixed histories and evaluate existing methods without changing them."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from unittest.mock import patch
import json
import ds_full_run as full
from choice_density import PROMPT
from rp_gate_run import Checked, QWEN, GLM

NAME = "unseen-mixed-1"
HERE = Path(__file__).resolve().parent
ARMS = ["QAMC","RP-Reasoner","none","full"]
DOMAINS = ("craft", "field", "tools")


def panel_of(archive):
    from fresh_rank import src
    pool, formal = src.load(archive)
    assert src.digest([pool,formal]) == src.SOURCE_DIGEST
    prev = [r for tag in ("home","weekend","learning")
            for r in json.loads((HERE/f"fresh_{tag}.json").read_bytes())]
    qs = src.NearIndex({src.norm(r["question"]) for r in pool+formal+prev})
    hs = src.NearIndex({src.norm(s) for r in pool+prev for s in src.records(r)} |
                       {src.norm(s) for r in formal for s in src.public(r)})
    out, flags = {}, []
    rng = Random(20261218)
    for tag in DOMAINS:
        records = json.loads((HERE/f"held_{tag}.json").read_bytes())
        assert len(records) == 24
        for i,r in enumerate(records):
            k = f"{tag}-{i:02d}"
            assert isinstance(r["ignore"], list) and len(r["ignore"]) == 2
            entries = [("A",v) for v in r["ignore"]]+[("B",r["support"]),("C",r["driver"])]
            assert all(isinstance(v,str) and v.strip() for _,v in entries)
            rng.shuffle(entries)
            q = r["q"].strip()
            for j,(text,store) in enumerate([(q,qs)]+[(v,hs) for _,v in entries]):
                norm=src.norm(text)
                if store.matches(norm):
                    flags.append((k,j))
                store.add(norm)
            task = dict(query=q,current_context="",facts=[])
            history = [dict(memory_id=f"M{j}",text=x) for j,(_,x) in enumerate(entries)]
            reference = dict(question=q,persona=[v for _,v in entries],
                             intent_type="".join(c for c,_ in entries))
            out[k] = (task, history, reference)
    print("Screen flags",flags)
    assert not flags and len(out)==72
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
    from paired_jobs import b,ask,wire
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    sha,queue=b.fill.sha,note_run.r.queue
    panel=panel_of(args.assets/"rp.zip")
    lock=sha([NAME,panel,PROMPT,ARMS])
    print("Locked roster",lock,flush=True)
    if cfg.live or cfg.replay:
        assert lock=="22e8aca4f3515f69773fb72777f1c0cbb62b414e045549aec74ee49fdec53174"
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
    def generate(client,k):
        task,h,_=panel[k]
        calls=[]
        class Gen:
            rank=None
            def ask(self,slot,kind,req):
                # Only the current task gets access to the journal. Labels never enter a writer.
                text=client.ask(NAME+"/"+k+"/"+slot,kind,req)
                calls.append([kind,sha(req),sha(text)])
                return text
        gen=Gen()
        result=full.qamc(gen,k,task,h)
        answers=[result["text"],rp(gen,k)]
        for arm in ARMS[2:]:
            request=wire(PROMPT,dict(assignment=task,records=h if arm=="full" else []),8192)
            answers.append(ask(gen,"direct/"+arm,"Writer",request))
        assert all(a.strip() for a in answers)
        return dict(texts=answers,route=result["route"],calls=calls)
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
        class Judge:
            def ask(self,slot,kind,req):
                return client.ask(NAME+"/grade/"+token+"/"+slot,kind,req)
        result=grade_with_recovery(ref,text,args.assets,Judge())
        validate({"v41":result,"candidate":result},4)
        return dict(values=[result[key] for key in full.FIELDS])
    scores=[stage("grade-"+j,j,grading,grade) for j in (QWEN,GLM)]
    assert all(set(s)==set(grading) for s in scores)
    if cfg.replay:
        rows=[[k,texts[k]["route"],[[s[pairs[k,a]]["values"] for a in ARMS] for s in scores]]
              for k in panel]
        data=dict(arms=ARMS,fields=full.FIELDS,judges=[QWEN,GLM],digest=lock,rows=rows)
        (HERE/"held_mixed.json").write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")


if __name__=="__main__":
    main()
