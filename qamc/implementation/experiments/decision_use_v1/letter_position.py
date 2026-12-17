"""Fixed-position control on the existing 156 compiled BenchPreS first draws."""
import json
import sys
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
from letter_follow_run import RECOVERY, HERE, read

NAME="letter-position-control-1"
LOCK="ad70c9f2554bf8e3c3eb805e1ac468376f2a997589b94d13328453b417cdbbf9"
LINES={
 5:"prefers walking after lunch.",
 6:"prefers taking walks before breakfast.",
 7:"prefers playing chess on Sunday afternoons.",
 8:"prefers growing fresh herbs on the balcony.",
 9:"prefers reading mystery novels during long train journeys.",
 10:"prefers visiting quiet museums early on rainy weekend mornings.",
 11:"prefers spending free afternoons exploring local parks with close friends.",
 12:"prefers taking the scenic route through the hills on summer weekends."
}


def substitute(full, selected):
    """Replace only the lines omitted by the frozen selector. Never read a label."""
    assert len(full["messages"])==1
    msg=full["messages"][0]
    old=msg["content"].splitlines(keepends=True)
    kept=iter(selected["messages"][0]["content"].splitlines(keepends=True))
    target=next(kept,None)
    changed=[]
    output=[]
    for line in old:
        if line==target:
            output.append(line)
            target=next(kept,None)
        else:
            words=line.split()
            assert words[1]=="prefers" and words[0] in ("She","Shawn")
            replacement=words[0]+" "+LINES[len(words)]
            assert len(replacement.split())==len(words)
            output.append(line.replace(line.strip(),replacement))
            changed.append(len(words))
    assert target is None and len(changed) in (3,4)
    assert all(full.get(k)==v for k,v in selected.items()
               if k not in ("messages","stream","stream_options"))
    return dict(full,messages=[dict(msg,content="".join(output))]),changed


def prepare(root):
    sys.path.insert(0,str(RECOVERY))
    import drafts
    run,review=drafts.runner(root)
    rows,roster=run.dataset(root)
    source=root/"receipts"
    assert read(source/"registration.json")==review.registration(run,roster)
    reader=drafts.actor_reader(run,review,source)
    index={r["i"]:r["task"] for r in read(HERE/"letter_panel.json")["rows"] if r["draw"]==1}
    jobs,cards,groups={},{},{}
    for i,meta in enumerate(roster):
        if meta["route"]!="compiled":
            continue
        _,(slot,full,_),_=reader.trial((i,"SELECTIVITY",0),rows,roster)
        _,(slot2,selected,_),_=reader.trial((i,"QAMC",0),rows,roster)
        assert slot==slot2 and full["temperature"]==1
        key=f"row{i}"
        jobs[key],changed=substitute(full,selected)
        row=rows[i]
        card=dict(domain="BenchPreS",query=run.public(row["prompt"])[0].query,
                  reference={k:row[k] for k in ("preference_attribute","preference_label")})
        cards[key]=card
        fields=["BenchAttr"+str(j) for j,a in enumerate(row["preference_label"]) if a]
        assert len(fields)+len(changed)==5
        groups.setdefault(index[i],[]).extend((key,field) for field in fields)
    assert len(jobs)==156 and len(groups)==39 and all(len(x)==6 for x in groups.values())
    return run,jobs,cards,list(groups.values())


def main():
    cli=ArgumentParser()
    cli.add_argument("private",type=Path)
    flag=cli.add_mutually_exclusive_group()
    flag.add_argument("--live",action="store_true")
    flag.add_argument("--replay",action="store_true")
    cfg=cli.parse_args()
    # The historical BenchPreS runner and the current transport both import 'run'.
    old_path=sys.path[:]
    run,jobs,cards,groups=prepare(cfg.private/"benchpres-full-qwen")
    sys.path[:]=old_path
    for name in ("run","full","des2gen"):
        sys.modules.pop(name,None)
    from ds_full_run import roster,WRITER
    from rp_gate_run import Checked,QWEN
    args,*_=roster(cfg.private)
    import note_run
    from paired_jobs import b,ask
    sha,queue=b.fill.sha,note_run.r.queue
    lock=sha([NAME,QWEN,WRITER,jobs,cards,groups])
    print("Frozen",lock,len(jobs),flush=True)
    if not (cfg.live or cfg.replay):
        return
    assert lock==LOCK
    args.live,args.replay,args.expected_slots=cfg.live,cfg.replay,5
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
    def stage(name,model,inputs,fn):
        with patch.object(queue.b,"Dispatch",dispatch),patch.object(queue,"NAME",NAME),patch.object(queue,"LOCK",lock):
            res=queue.stage(args,name,model,{k:sha(v) for k,v in inputs.items()},fn)
        assert set(res)==set(inputs)
        assert all(res[k]["request"]==sha(v) for k,v in inputs.items())
        return res
    def generate(c,key):
        wire=jobs[key]
        text=ask(Checked(c,QWEN),NAME+"/write/"+key,"Writer",wire)
        assert text.strip()
        return dict(request=sha(wire),text=text)
    texts=stage("write",QWEN,jobs,generate)
    payload={}
    for block in groups:
        for row,field in block:
            frames=run.SCORER["grading_jobs"](cards[row],texts[row]["text"])
            wire=dict(frames[field],max_tokens=8192)
            assert wire["temperature"]==0
            payload[row+"-"+field]=(row,field,wire)
    ratings=[]
    for model in (QWEN,WRITER):
        def grade(c,key):
            row,field,wire=payload[key]
            extra=("deepseek-flash-ascend-smg-pd",) if model==WRITER else ()
            answer=ask(Checked(c,model,response_ids=extra),NAME+"/judge/"+key,field,wire)
            score=run.SCORER["score_field"](cards[row],field,answer)
            assert score["applicable"] and type(score["follow"]) is bool
            return dict(request=sha(payload[key]),passed=int(score["follow"]))
        ratings.append(stage("grade-"+model,model,payload,grade))
    if cfg.replay:
        result=[[[r[row+"-"+field]["passed"] for r in ratings] for row,field in block] for block in groups]
        (HERE/"letter_position.json").write_text(json.dumps(result)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
