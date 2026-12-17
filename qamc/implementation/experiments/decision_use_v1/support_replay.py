"""Counterfactual projection on stored advice drafts. Exclude labels from packet formation."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import json
import ds_full_run as full
from rp_gate_run import Checked,QWEN,GLM
from support_audit import trace

NAME="supported-projection-1"
HERE=Path(__file__).resolve().parent
POLICIES=("strict","one_decisive","both_use")


def visible(req):
    return {e["memory_id"] for e in json.loads(req["messages"][-1]["content"])["history"]}


def variants(packet,rec,narrow):
    """Keep selected explicit exceptions. Only expand the original nonempty intersection."""
    if "before" not in rec or rec["before"]==packet:
        return {}
    proposed=visible(rec["before"])
    current=visible(packet)
    assert current and current<proposed
    out={}
    for policy in POLICIES[1:]:
        keep=set(current)
        for i in proposed-current:
            top={rec[reader][i][0] for reader in ("IPE","MLE")}
            if "A" not in top and ("C" in top or policy=="both_use"):
                keep.add(i)
        mask={r["memory_id"]:("CAB" if r["memory_id"] in keep else "ABC")
              for r in json.loads(rec["before"]["messages"][-1]["content"])["history"]}
        result=narrow(rec["before"],mask,mask)
        assert visible(result)==keep
        assert result["messages"][0]==packet["messages"][0]
        if keep==current:
            assert result==packet
        else:
            out[policy]=result
    return out


def main():
    cli=ArgumentParser()
    cli.add_argument("private",type=Path)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--live",action="store_true")
    mode.add_argument("--replay",action="store_true")
    cfg=cli.parse_args()
    args,prior,_,refs=full.roster(cfg.private)
    args.live,args.replay,args.expected_slots=cfg.live,cfg.replay,5
    import note_run,held_mixed
    from paired_jobs import b,ask
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    sha,queue=b.fill.sha,note_run.r.queue
    rows,stored=trace(cfg.private)
    narrow=b.fill.entry_render.base_generate.__globals__["incumbent"].__globals__["narrow_writer"]
    packets,selected={},{}
    adapt=b.fill.entry_render.base_generate.__globals__["adapt"]
    for (split,k),(task,_,req,rec) in stored.items():
        if "before" in rec:
            rec=dict(rec,before=adapt(task["query"],rec["before"]))
        for arm,new in variants(req,rec,narrow).items():
            slot=sha(new)
            packets[slot]=new
            selected[split,k,arm]=slot
    # Join references only after producing every masked packet.
    fresh=held_mixed.panel_of(args.assets/"rp.zip")
    all_rows={}
    data=json.loads((HERE/"two_writer_scores.json").read_bytes())
    for ix,(k,m) in enumerate(zip(sorted(prior),data,strict=True)):
        assert m[:2]==list(refs[k][:2])
        all_rows["release",k]=[ix,m[0],prior[k][-1],m[-1][:2]]
    new=json.loads((HERE/"held_mixed.json").read_bytes())["rows"]
    for ix,(k,route,s) in enumerate(new):
        all_rows["fresh",k]=[ix,ix,fresh[k][-1],[v[0] for v in s]]
    lock=sha([NAME,POLICIES,sorted(selected.items()),sorted(all_rows.items())])
    print("Locked",lock,"distinct writes",len(packets),flush=True)
    if cfg.live or cfg.replay:
        assert lock=="e574973431bcca31fae6b7690e4ddfde8ef1447d2ef1ee9f5832ba8e20fa6a88"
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
        with patch.object(queue.b,"Dispatch",dispatch),patch.object(queue,"NAME",NAME),patch.object(queue,"LOCK",lock):
            return queue.stage(args,label,model,{i:i for i in ids},lambda c,i:fn(Checked(c,model),i))
    def generate(client,slot):
        ans=ask(client,NAME+"/write/"+slot,"Writer",packets[slot])
        assert ans.strip()
        return dict(text=ans)
    texts=stage("write",QWEN,packets,generate)
    if not (cfg.live or cfg.replay):
        return
    grading,links={},{}
    for (split,k,arm),slot in selected.items():
        ref=all_rows[split,k][2]
        text=texts[slot]["text"]
        token=sha([ref,text])
        links[split,k,arm]=token
        grading[token]=ref,text
    def grade(client,token):
        ref,text=grading[token]
        for n in range(3):
            class Judge:
                def ask(self,slot,kind,req):
                    return client.ask(f"{NAME}/grade/{token}/{n}/"+slot,kind,req)
            val=grade_with_recovery(ref,text,args.assets,Judge())
            try:
                validate({"v41":val,"candidate":val},len(ref["persona"]))
            except ValueError as exc:
                if n==2 or str(exc)!="Out-of-range judgment":
                    raise
                continue
            return dict(values=[val[x] for x in full.FIELDS])
    scores=[stage("grade-"+j,j,grading,grade) for j in (QWEN,GLM)]
    if not cfg.replay:
        return
    assert all(set(s)==set(grading) for s in scores)
    export={}
    traced={(tag,k):obs for tag,v in rows.items() for k,_,obs in v}
    for (split,k),(ix,q,ref,original) in all_rows.items():
        alternatives=[]
        for arm in POLICIES[1:]:
            token=links.get((split,k,arm))
            alternatives.append([s[token]["values"] for s in scores] if token else None)
        export.setdefault(split,[]).append([ix,q,traced.get((split,k),[]),original,*alternatives])
    out=dict(lock=lock,policies=POLICIES,fields=full.FIELDS,rows=export)
    Path(__file__).with_suffix(".json").write_text(json.dumps(out,separators=(",",":"))+"\n",encoding="utf8")


if __name__=="__main__":
    main()
