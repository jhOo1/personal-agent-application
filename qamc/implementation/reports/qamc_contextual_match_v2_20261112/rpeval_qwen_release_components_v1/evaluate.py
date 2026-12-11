"""Run the two Qwen component interventions with exact wire and outcome reuse."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import importlib.util
import sys

HERE=Path(__file__).resolve().parent
prior=HERE.parent/"release_backbone_letter_half_v1"
spec=importlib.util.spec_from_file_location("release_execution",prior/"evaluate.py")
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
release=base.release
from entry_render import generate
import exclusion_policy
bypass=run_path(str(HERE.parent/"final_admission_ablation_v1/trial.py"))["bypass"]
read,pin,sha=base.read,base.pin,base.sha
original=release.PRIVATE
private=base.RAW/HERE.name/"private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
release.PRIVATE=private
arms=("QAMC","ALLOW_READER_DENIAL","WITHOUT_PROJECTION")

class Journal(release.Dispatcher):
    def ask(self,stage,wire):
        assert wire["model"]=="qwen3.8-flash"
        key=sha(wire)+".json"
        bound=original/"bindings"/key
        with self.guard:
            if bound.is_file() and not (private/"bindings"/key).exists():
                pin(private/"bindings"/key,read(bound))
        return super().ask(stage,wire)

def intervention(arm):
    if arm=="ALLOW_READER_DENIAL":
        return bypass()
    if arm=="WITHOUT_PROJECTION":
        return patch.object(exclusion_policy,"exclusion_writer",lambda wire,ipe,mle:wire)
    assert arm=="QAMC"
    return nullcontext()

def run(mode):
    cards=release.load_inventory()
    registry=read(original/"registration.json")
    assert len(cards)==600 and all(registry["cards"][c["uid"]]==sha(c) for c in cards)
    assert sorted(Counter(c["track"] for c in cards).values())==[150]*4
    _,service=release.old.prior.enrollment()
    assert service==registry["service"]
    pin(private/"registration.json",{"uids":[c["uid"] for c in cards],"arms":list(arms),"model":base.QWEN,
                                     "judge":base.QWEN,"service":service,"protocol":sha((HERE/"PROTOCOL.md").read_bytes())})
    with bypass():pass
    if mode=="prepare":
        print("Verified frozen 600-task roster and Qwen ablation hooks; no API calls.",flush=True)
        return
    assert mode=="run"
    assert (HERE.parent/"rpeval_gpt41_five_release_v1/RESULTS.json").is_file()
    dispatch=Journal(service,base.archive(service),True)
    transport=private/"transport"
    transport.mkdir(mode=0o700,exist_ok=True)
    if not (transport/"DISPATCH_SECONDS").exists():(transport/"DISPATCH_SECONDS").write_text("1.0\n")
    def work(c):
        uid=c["uid"]
        out=private/"outcomes"/(sha([uid,arm])+".json")
        if out.exists():return
        key=sha([uid,"QAMC"])+".json"
        old=read(original/"answers"/key)
        terminal=[]
        def call(stage,wire):
            if stage in ("Actor","Writer"):terminal.append(sha(wire))
            try:return {"status":"OK","answer":dispatch.ask(stage,wire)}
            except release.Ended as exc:return {"status":str(exc),"answer":None}
        answer=None
        scores={}
        matched=False
        try:
            generated=generate(c["task"],c["sources"],call)
            status=generated["status"]
            if status=="OK":
                answer=generated["answer"]
                if not isinstance(answer,str) or not answer.strip():raise release.Ended("EMPTY_ANSWER")
                matched=old["status"]=="OK" and answer==old["answer"]
                if matched:
                    record=read(original/"scores"/key)
                    scores,status=record["scores"],record["status"]
                else:
                    scores=release.grade(c,answer,dispatch)
                    status="GRADED" if scores.get("Micro") is not None else "INCOMPLETE_SCORE"
        except (release.Ended,*base.MISSING) as exc:
            status=str(exc) if isinstance(exc,release.Ended) else "INVALID_"+type(exc).__name__
        pin(out,{"status":status,"scores":scores,"writers":terminal,"answer_digest":sha(answer) if answer else None,
                 "used_release_grade":matched})
    for arm in arms:
        with intervention(arm), ThreadPoolExecutor(max_workers=32) as pool:
            for i,_ in enumerate(pool.map(work,cards),1):
                if i%100==0:print(arm,i,"/ 600",flush=True)
    pin(private/"finished.json",{"tasks":600,"arms":list(arms)})

if __name__=="__main__":
    with release.old.prior.PROBE.runner_lock(private/"runner.lock"):
        run(sys.argv[2])
