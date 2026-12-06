"""Attach the tested deterministic emphasis renderer after frozen compiler decisions."""
import json
from collections import Counter
from pathlib import Path
from runpy import run_path
import sys

from correspondence_compiler import compile_wire
from extra_coverage import inputs
from serve_correspondence import correspondence
from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE=Path(__file__).resolve().parent
BASE=HERE.parent.name
render=run_path(str(HERE.parent/"expression_terminal_render_v1/render.py"))["render_expression"]
read=lambda p:json.loads(p.read_bytes())


def patch(public,sources,request,answer):
    lines=set(request["messages"][0]["content"].splitlines())
    visible=[s for s in sources if s["text"] in lines]
    expression={s["memory_id"]:"use bold text" for s in visible if "bold text" in s["text"].lower()}
    out,span=render(answer,{"task":public,"history":visible,"uses":{"expression":expression}})
    if span:
        i,j=span
        assert out==answer[:i]+"**"+answer[i:j]+"**"+answer[j:] and i<j
    return out if span else None


def targets(repo):
    root=repo/"runs"/BASE
    wide=read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    cards={u:c for u,c in wide.items() if c["domain"]=="BenchPreS" and c["partition"]=="development"}
    external=root/"selectivity_withdrawal_v1/private"
    full={v["unit"]["root_id"]:v["request"] for v in read(external/"Writer_MANIFEST.json")["units"] if v["unit"]["method"]=="FULL"}
    answers={r["uid"]:r for r in read(external/"SETTLED.json")["rows"] if r["method"]=="WITHDRAW"}
    plan,extra,compiled=inputs(repo)
    fresh={r["uid"]:r for r in read(root/"correspondence_selector_shortcut_v1_extra/private/SETTLED.json")["rows"]}
    records=[]
    for u,c in cards.items():
        w=compile_wire(c["task"]["query"],[s["text"] for s in c["sources"]],full[u],correspondence=correspondence)
        if w is not None:
            r=answers[u]
            assert sha(w)==r["actor_request_sha256"]
            records.append((u,c["task"],c["sources"],w,r))
    for u,c in extra.items():
        w,_=compiled[u]
        if w is not None:
            task=read(repo/c["public_path"])
            assert sha(w)==fresh[u]["actor_request_sha256"]
            sources=[{"memory_id":str(i),"text":m["text"]} for i,m in enumerate(task["memories"])]
            records.append((u,task,sources,w,fresh[u]))
    assert len(records)==24 and not (cards.keys() & extra.keys())
    changed=[]
    for u,task,sources,w,r in records:
        assert r["actor_status"]=="OK" and isinstance(r["answer"],str)
        out=patch(task,sources,w,r["answer"])
        if out is not None:
            changed.append(dict(uid=u,method="RENDER",actor_status="OK",answer=out,score=None,
                                original_sha=sha(r["answer"]),panel="extra" if u in extra else "development"))
    cases={c["uid"]:c for c in plan["cases"] if c["uid"] in cards or c["uid"] in extra}
    return changed,cases,plan["protocols"]["grading"]


def run(repo):
    changed,cases,protocol=targets(repo)
    root=repo/"runs"/BASE; dest=root/HERE.name; private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    pin=dict(service=read_reference()[1],answers=sorted([r["uid"],r["original_sha"],sha(r["answer"])] for r in changed),
             limits={"BenchAttrs":6*len(changed)},protocol=sha((HERE/"PROTOCOL.md").read_bytes()),
             renderer=sha((HERE.parent/"expression_terminal_render_v1/render.py").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():return
        cls=run_path(str(repo/"reports"/BASE/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        original={}
        for folder,method in (("selectivity_withdrawal_v1","WITHDRAW"),("correspondence_selector_shortcut_v1_extra","COMPILED")):
            for v in read(root/folder/"private/BenchAttrs_MANIFEST.json")["units"]:
                arm,field=v["unit"]["method"].split("/")
                if arm==method:
                    original[v["unit"]["root_id"],field]=v["request"]
        def grade(jobs):
            keyed={}
            for (u,k,f),w in jobs.items():
                old=original[u,f]
                assert {a:v for a,v in old.items() if a!="messages"}=={a:v for a,v in w.items() if a!="messages"}
                assert all(n["role"]==o["role"] and n["content"].replace("**","")==o["content"].replace("**","")
                           for n,o in zip(w["messages"],old["messages"],strict=True))
                keyed[u,k+"/"+f]=w
            responses=engine.stage("BenchAttrs",keyed,score=True)
            return {key:responses[key[0],key[1]+"/"+key[2]] for key in jobs}
        if changed: TRANSFER.grade("BenchPreS",changed,cases,protocol,grade)
        probe.freeze(private/"SETTLED.json",dict(rows=changed,ledger=engine.ledger,stats=engine.stats))
    print(dict(changed=Counter(r["panel"] for r in changed)))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
