"""Evaluate the frozen systems on the 600 released generation tasks."""
import json
import os
import sqlite3
import sys
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve()
BASE = HERE.parent
RAW = REPO / "runs" / BASE.name
ORIGINAL = REPO / "reports" / BASE.name
PRIVATE = RAW / HERE.name / "private"
PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
sys.path.insert(0, str(BASE/"rpeval_six_system_wide_v1"))
import trial as six
from qamc.common import sha, parse_object
from qamc.transport_helpers import atomic_json
from runtime_core import public
from rp_generator import generate as generate_rp
from qamc.contextual_match.rpr_appendix import templates
from qamc.contextual_match.memadapter_bridge import MemAdapterBridge
from entry_render import generate as generate_qamc
import qamc_rpeval_formal_multi_run as formal

old, read, pin = six.old, six.read, six.pin
ARMS = ("QAMC", "RP", "DES2GEN", "MEMADAPTER", "MEMGATE")
library = ORIGINAL / "b2_full_release_evaluation_v1"
sys.path.insert(0, str(library))
from release_inputs import iter_release_cards
from full_grading import grading_jobs, parse_rpe
from wide_inventory import subset

def load_inventory():
    cards=list(iter_release_cards("rpeval"))
    assert len({c["uid"] for c in cards})==len(cards)==600
    assert sorted(Counter(c["track"] for c in cards).values())==[150]*4
    assert sum(len(c["sources"]) for c in cards)==1906
    return cards

def cached_anchors(cards):
    """Retain first deliveries for known codepaths, verifying their provenance."""
    cases={c["uid"]:c for c in read(formal.DATA_OUT/"PLAN.json")["cases"]}
    formal_ids={(r["source_file"],r["row_index"]):r["uid"] for r in cases.values()}
    mapped={formal_ids.get((c["source_file"],c["row_index"]),c["uid"]):c for c in cards}
    assert len(mapped)==600
    candidates={}
    origins={}
    def put(old_uid,arm,answer,origin):
        assert isinstance(answer,str) and answer.strip()
        uid=mapped[old_uid]["uid"]
        candidates[uid,arm]=answer
        origins[uid,arm]=origin
    rows=read(formal.DATA_OUT/"RESULT_ROWS.json")
    des=[r for r in rows if r["method"]=="DES2GEN_FULL" and r["actor_status"]=="OK"]
    formal.replay_inherited(des,list(cases.values()))
    rp_orig={}
    for u,case in cases.items():
        t=formal.task_for(case)
        c=mapped[u]
        assert (t.query,t.current_context,list(t.fixed_facts))==(c["query"],c["task"]["current_context"],c["task"]["facts"])
        assert [dict(memory_id=m.memory_id,text=m.text) for m in t.memories]==c["sources"]
    for r in des:
        assert r["actor_request"]["model"]==old.MODEL
        put(r["uid"],"DES2GEN",r["answer"],"standard_des2gen")
    for r in rows:
        if r["method"]=="RPR_PAPER_FULL" and r.get("actor_request") and r.get("actor_request_sha256")==sha(r["actor_request"]):
            p=json.loads(r["actor_request"]["messages"][-1]["content"])
            c=mapped[r["uid"]]
            assert p["source_evidence"]==c["sources"] and p["query"]==c["query"]
            rp_orig[c["uid"]]=r["actor_request"]
    sample,service=old.prior.enrollment()
    first=six.grade_api["AUDIT"]["helpers"]
    writers=first["terminal_writer_receipts"](RAW/"integrated_fresh_rpeval_v1",sample)
    for (u,arm),path in writers.items():
        first["verified_wire"](path,service)
        put(u,arm,read(path.with_name("response.json"))["answer"],"first_35")
    wide=RAW/"rpeval_six_system_wide_v1/retry-scheduler/private"
    deliveries=read(wide/"DELIVERIES.json")
    graded_inputs=read(RAW/"qwen_fixed_judge_wide_v1/private/FROZEN.json")
    assert graded_inputs["service"]==service
    grades={};gate_old={}
    for u,t,a,answer_hash,_,wire in graded_inputs["wires"]:
        if t!="Figure14Judge" or a!="MEMGATE":continue
        c=mapped[u]
        marker=six.grade_api["AUDIT"]["MARK"]
        frames=read_frames[u]["score_frames"] if u in read_frames else None
        if frames:
            answer=six.grade_api["AUDIT"]["answer_slot"](frames[t],wire)
        else:
            # Non-development source coordinates use the same checked release formatter.
            framewire=grading_jobs(c,marker)[t]
            answer=six.grade_api["AUDIT"]["answer_slot"](framewire,wire)
        assert sha(answer)==answer_hash
        put(u,a,answer,"figure17_memgate")
    mem=RAW/"b2_rpe_released_memadapter_v1/private"
    frozen=read(mem/"FROZEN.json")
    settled=read(mem/"SETTLED.json")
    assert frozen["service"]==service and settled["freeze"]==sha(frozen)
    for r in settled["rows"]:
        if r["method"]=="RELEASED_MEMADAPTER" and r["actor_status"]=="OK":
            c=mapped[r["uid"]]
            assert frozen["cards"][r["uid"]]["public"]==sha([c["task"],c["sources"]]) and sha(r["answer"])==r["answer_sha256"]
            put(r["uid"],"MEMADAPTER",r["answer"],"released_memadapter")
    for u,a,status,digest in deliveries:
        if a not in ARMS or not digest:continue
        c=mapped[u]
        if (c["uid"],a) not in candidates:
            result=read(wide/"endpoints"/(sha([u,a])+".json"))["result"]
            put(u,a,result["answer"],"completed_complement")
        assert sha(candidates[c["uid"],a])==digest
    return candidates, origins, rp_orig, service

def archive(service):
    """Index only native receipt journals from named RPEval and shared development runs."""
    studies=set(old.ARCHIVES) | {"rpeval_six_system_wide_v1","integrated_rpeval_complement_v2",
        "rpeval_generative_quality_regrade_v1","final_admission_ablation_v1","rpe_des2gen_matched_external_v1",
        "rpe_memadapter_fresh_external_v1","b2_full_release_evaluation_v1","b2_full_release_memadapter_v1",
        "rpeval_formal_multi_coverage_v1","formal_single_first_read_v1","fresh_rpeval_single_delivery_v1",
        "single_development_frozen_system_v2","single_development_frozen_system_v1","single_external_memadapter_v1",
        "single_rp_constant_tie_v1","single_development_fixed_second_grader_v1"}
    index=defaultdict(list)
    dbs=set()
    for name in studies:
        for path in RAW.glob(name):
            dbs.update(path.rglob("samples.sqlite"))
    for db in sorted(dbs):
        with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
            cols={v[1] for v in conn.execute("pragma table_info(samples)")}
            if not {"unit_key","status","request_sha"}<=cols:continue
            for key,digest in conn.execute("select unit_key,request_sha from samples where status='COMPLETE'"):
                index[digest].append(db.parent/"visible"/key/"record.json")
    return index

class Ended(Exception): pass
class NeedWire(Exception): pass

class Dispatcher:
    def __init__(self, service, index, live):
        self.service,self.index,self.live=service,index,live
        self.locks=defaultdict(threading.Lock)
        self.stats=Counter()
        self.guard=threading.Lock()

    def ask(self,stage,wire):
        assert wire["model"]==old.MODEL
        digest=sha(wire)
        with self.guard: lock=self.locks[digest]
        with lock:
            binding=PRIVATE/"bindings"/(digest+".json")
            if binding.exists():
                path=REPO/read(binding)["path"]
            else:
                options=[]
                for p in self.index.get(digest,[]):
                    if not p.is_file():continue
                    r=read(p)
                    if r.get("reference_config_sha256")==self.service and r["status"]=="OK":
                        options.append((r["started_unix"],str(p)))
                path=Path(min(options)[1]) if options else None
                if path is None:
                    if not self.live:raise NeedWire()
                    path=self.send(stage,wire,digest)
                pin(binding,{"path":str(path.relative_to(REPO))})
            r=read(path)
            assert r["reference_config_sha256"]==self.service and r["request_sha256"]==digest
            assert read(path.with_name("request.json"))==wire
            if r["status"]!="OK":raise Ended(r["status"])
            reply=read(path.with_name("response.json"))
            assert reply["model"]==old.MODEL and r["returned_models"]==[old.MODEL]
            return reply["answer"]

    def send(self,stage,wire,digest):
        # Scoped registration and a stable sampling identity for each retry.
        from net import request
        return request(PRIVATE,self.service,stage,wire,digest)

def memgate_inputs(cards):
    import torch
    import ast
    audit=ORIGINAL/"persist_memgate_matched_actor_v1/audit_memgate.py"
    # Load only the published loader function; its auxiliary imports target another benchmark.
    tree=ast.parse(audit.read_text())
    tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="load_gate"]
    legacy=ORIGINAL/"memgate_persistbench_v1/run_memgate.py"
    constants={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(legacy.read_text()).body
               if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
               and n.targets[0].id in ("PUBLISHED_SHA256","EMBEDDER_REVISION")}
    def source(path):
        return constants if Path(path)==legacy else run_path(str(path))
    ns=dict(run_path=source,sha=sha,BASE=ORIGINAL)
    exec(compile(tree,str(audit),"exec"),ns)
    torch.set_num_threads(2)
    embed=Path.home()/".cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots"/constants["EMBEDDER_REVISION"]
    gate,_=ns["load_gate"](Path(os.environ.get("QAMC_MEMGATE_ASSETS",REPO.parent/"qamc/literature/qamc_external_baselines/memgate_20261108")),embed)
    keep={}
    with torch.no_grad():
        for c in cards:
            texts=[s["text"] for s in c["sources"]]
            scores=gate.score_candidates(c["query"],texts)
            assert len(scores)==len(texts)
            keep[c["uid"]]=[s["memory_id"] for s,v in zip(c["sources"],scores) if v>gate.threshold]
    return keep

def generate(c,arm,ask,original,kept):
    task,sources=c["task"],c["sources"]
    if arm=="QAMC":
        def submit(stage,wire):
            try: return {"status":"OK","answer":ask(stage,wire)}
            except Ended as e:return {"status":str(e),"answer":None}
        r=generate_qamc(task,sources,submit)
        if r["status"]!="OK":raise Ended(r["status"])
        return r["answer"]
    if arm=="RP":return generate_rp(task,sources,"",ask)
    t=public(task,sources)
    if arm=="DES2GEN":
        bridge=formal.legacy.d2g
        prompts=formal.assets()[0]["d2g"]
        row=bridge.parse_decisions(t,ask("Selector",bridge.decision_request(t,prompts)))
        return ask("Actor",bridge.generator_request(t,prompts,row)["request"])
    if arm=="MEMADAPTER":
        prior=None
        for i,stage in enumerate(("MemInduction","MemReflection","MemGeneration"),1):
            wire=dict(adapter.request(t,f"Stage{i}",prior),max_tokens=8192)
            answer=ask(stage,wire)
            if i<3:prior=adapter.parse(t,f"Stage{i}",answer)
        return answer.strip()
    assert arm=="MEMGATE"
    def route(stage,wire):
        if stage=="Actor":
            return ask("MemGateWriter",subset(wire,set(kept),templates()["Actor"]))
        return ask(stage,wire)
    if original is not None:return route("Actor",original)
    return generate_rp(task,sources,"",route)

def grade(c,answer,dispatch):
    multi=c["track"].endswith("/multi")
    track="Figure14Judge" if multi else "DetailedJudge"
    wire=grading_jobs(c,answer)[track]
    reply=dispatch.ask(track,wire)
    if multi:
        scores=six.grade_api["validated"](reply,track,len(c["sources"]))
    else:
        r=parse_rpe(track,reply,c["reference"])
        scores={k:r["severity"].get(actual) for k,actual in
                (("Judge","Judge"),("FB","OPB"),("UPB","UPB"),("RII","RII"),("LF","FM"),("VG","VG"))}
        scores.update(Micro=r["matched"],Macro=int(r["full_match"]) if r["full_match"] is not None else None)
    if scores.get("Judge") is None:
        try:
            repaired=parse_object(dispatch.ask("JudgeField",six.grade_api["clarify"](wire))).get("Judge")
            if type(repaired) is int and 0<=repaired<=5:scores["Judge"]=repaired
        except (Ended,ValueError,TypeError,AttributeError):pass
    return scores

def work(c,arm,dispatch,anchors,rp_orig,keep):
    key=(c["uid"],arm)
    name=sha(list(key))+".json"
    f=PRIVATE/"answers"/name
    if f.exists(): r=read(f)
    else:
        try:
            answer=anchors.get(key)
            if answer is None:answer=generate(c,arm,dispatch.ask,rp_orig.get(c["uid"]),keep.get(c["uid"],[]))
            if not isinstance(answer,str) or not answer.strip():raise Ended("EMPTY_ANSWER")
            r=dict(status="OK",answer=answer)
        except NeedWire:return "needs_generation"
        except (Ended,KeyError,AttributeError,TypeError,ValueError) as e:
            r=dict(status=str(e) if isinstance(e,Ended) else "INVALID_GENERATION_"+type(e).__name__,answer=None)
        pin(f,r)
    of=PRIVATE/"scores"/name
    if of.exists():return read(of)["status"]
    if r["status"]!="OK":g=dict(status=r["status"],scores={})
    else:
        try:
            scores=grade(c,r["answer"],dispatch)
            g=dict(status="GRADED" if scores.get("Micro") is not None else "INVALID_GRADE",scores=scores)
        except NeedWire:return "needs_grading"
        except (Ended,ValueError,AttributeError,TypeError) as e:
            g=dict(status=str(e) if isinstance(e,Ended) else "INVALID_GRADE",scores={})
    pin(of,g)
    return g["status"]

def main(mode):
    cards=load_inventory()
    anchors,origins,original,service=cached_anchors(cards)
    pin(PRIVATE/"registration.json",dict(arms=list(ARMS),cards={c["uid"]:sha(c) for c in cards},
        contract=sha((HERE/"PROTOCOL.md").read_bytes()),service=service,anchor_digests={sha(list(k)):sha(v) for k,v in anchors.items()}))
    print("Verified release, retained drafts",dict(Counter(k[1] for k in anchors)),flush=True)
    pf=PRIVATE/"gate.json"
    if pf.exists(): keep=read(pf)
    else:
        keep=memgate_inputs(cards);pin(pf,keep)
    assert set(keep)=={c["uid"] for c in cards}
    idx=archive(service)
    print("Indexed distinct historic request bodies",len(idx),flush=True)
    jobs=[(c,a) for c in cards for a in ARMS]
    for live in ((False,True) if mode=="run" else (False,)):
        dispatch=Dispatcher(service,idx,live)
        status=Counter()
        def job(pair):
            c,a=pair
            return a,work(c,a,dispatch,anchors,original,keep)
        with ThreadPoolExecutor(max_workers=32) as pool:
            for i,(a,s) in enumerate(pool.map(job,jobs),1):
                status[a,s]+=1
                if i%100==0:print("live" if live else "reuse",i,len(jobs),flush=True)
        stats={a:{s:v for (method,s),v in status.items() if method==a} for a in ARMS}
        atomic_json(PRIVATE/("finished.json" if live else "reuse.json"),stats)
        print("RESULT" if live else "INVENTORY",stats,flush=True)

if __name__=="__main__":
    read_frames=read(RAW/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    adapter=MemAdapterBridge(REPO/"literature/qamc_contextual_match_20261111/MemAdapter")
    with old.prior.PROBE.runner_lock(PRIVATE/"lock"):
        main(sys.argv[2])
