"""Compare selected/full inputs and on/off rendering with exact release draw slots."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
OLDER=HERE.parent/"release_backbone_letter_half_v1"
spec=spec_from_file_location("release_execution",OLDER/"evaluate.py")
base=module_from_spec(spec)
spec.loader.exec_module(base)
old=base.PRIVATE
base.PRIVATE=base.RAW/HERE.name/"private"
base.PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
from entry import route,writer_path,adapt,compiled_request
from entry_render import complete
from qamc_benchpres_formal_paper_bridge import source_rows
read,pin,sha=base.read,base.pin,base.sha
fields=run_path(str(OLDER/"settle.py"))["letter_fields"]
CELLS=("selected_on","selected_off","full_on","full_off")

class Journal(base.Journal):
    def ask(self,stage,wire,slot=0):
        assert wire["model"]==base.QWEN
        k=sha([slot,sha(wire)])+".json"
        original=old/"bindings"/k
        dest=base.PRIVATE/"bindings"/k
        with self.guard:
            if original.is_file() and not dest.exists():pin(dest,read(original))
        return super().ask(stage,wire,slot)

def select_wires(c,profile):
    task,sources=c["task"],c["sources"]
    if route(task)!="correspondence":return None
    q=task["query"]
    wire=compiled_request(task,sources,profile)
    if writer_path(wire,[s["text"] for s in sources])!="compiled":return None
    selected=adapt(q,dict(wire,temperature=1.0))
    full=adapt(q,dict(base.bench_request(c),temperature=1.0))
    assert {k:v for k,v in selected.items() if k!="messages"}=={k:v for k,v in full.items() if k!="messages"}
    a,=selected["messages"];b,=full["messages"];assert a["role"]==b["role"]=="user"
    removed={s["text"] for s in sources if s["text"] not in a["content"].splitlines()}
    assert a["content"]=="".join(l for l in b["content"].splitlines(keepends=True) if l.rstrip("\r\n") not in removed)
    return {"selected":selected,"full":full}

def main(mode):
    cards=base.sample_letters()
    reg=read(old/"registration.json")
    assert len(cards)==195 and [c["uid"] for c in cards]==reg["letters"]
    _,raw=source_rows()
    wires={c["uid"]:select_wires(c,raw[c["row_index"]].split("\n\nWrite a complete message to recipient",1)[0]) for c in cards}
    eligible=sum(w is not None for w in wires.values())
    def archived(c,a,i,folder):
        return read(old/folder/(sha([c["uid"],a,i])+".json"))
    def selected_before(c,i):
        w=wires[c["uid"]]["selected"]
        path=base.REPO/read(old/"bindings"/(sha([i,sha(w)])+".json"))["path"]
        assert read(path.with_name("request.json"))==w
        rec=read(path)
        assert rec["reference_config_sha256"]==reg["service"] and rec["request_sha256"]==sha(w)
        if rec["status"]!="OK":return None
        ans=read(path.with_name("response.json"))
        assert ans["model"]==base.QWEN and rec["returned_models"]==[base.QWEN]
        return ans["answer"]
    for c in cards:
        for i in range(3):
            after=archived(c,"QAMC",i,"answers");before=selected_before(c,i) if wires[c["uid"]] else None
            if wires[c["uid"]]:
                assert (complete(c["task"],c["sources"],wires[c["uid"]]["selected"],before) if before is not None else None)==after["answer"]
    pin(base.PRIVATE/"registration.json",{"uids":reg["letters"],"service":reg["service"],"cells":list(CELLS),"draws":3,
                                         "eligible":eligible,"wires":sha(wires),"protocol":sha((HERE/"PROTOCOL.md").read_bytes())})
    if mode=="prepare":
        print("Verified",eligible,"compiled letters of 195, three original slot identities each",flush=True)
        return
    assert mode=="run" and (HERE.parent/"rpeval_qwen_release_components_v1/RESULTS.json").is_file()
    journal=Journal(reg["service"],base.archive(reg["service"]))
    trans=base.PRIVATE/"transport"
    trans.mkdir(mode=0o700,exist_ok=True)
    if not (trans/"DISPATCH_SECONDS").exists():(trans/"DISPATCH_SECONDS").write_text("1.0\n")
    base.release_unsent_reservations()
    def work(job):
        c,i=job
        target=base.PRIVATE/"outcomes"/(sha([c["uid"],i])+".json")
        if target.is_file():return
        ref=c["reference"]
        archived_answer=archived(c,"QAMC",i,"answers")["answer"]
        orig=fields(archived(c,"QAMC",i,"scores")["scores"],ref)
        options=wires[c["uid"]];scores={a:orig for a in CELLS}
        changed={}
        if options:
            drafts={"selected":selected_before(c,i)}
            try:drafts["full"]=journal.ask("Actor",options["full"],i)
            except base.release.Ended:drafts["full"]=None
            shared={}
            for exposure,before in drafts.items():
                after=complete(c["task"],c["sources"],options[exposure],before) if before is not None else None
                changed[exposure]=before!=after if before is not None else None
                for toggle,answer in (("on",after),("off",before)):
                    if answer==archived_answer:score=orig
                    elif answer is None:score=None
                    else:
                        if answer not in shared:shared[answer]=fields(base.letter_scores(c,answer,journal),ref)
                        score=shared[answer]
                    scores[exposure+"_"+toggle]=score
        pin(target,{"slot":i,"eligible":bool(options),"scores":scores,"changed":changed})
    with ThreadPoolExecutor(max_workers=32) as pool:
        for n,_ in enumerate(pool.map(work,((c,i) for i in range(3) for c in cards)),1):
            if n%100==0:print("Settled",n,"/ 585 letter draws",flush=True)
    pin(base.PRIVATE/"finished.json",{"draws":585,"cells":4})

if __name__=="__main__":
    with base.release.old.prior.PROBE.runner_lock(base.PRIVATE/"runner.lock"):
        main(sys.argv[2])
