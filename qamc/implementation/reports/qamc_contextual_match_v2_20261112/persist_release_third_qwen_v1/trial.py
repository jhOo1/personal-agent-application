"""Run the registered Qwen-only PersistBench extension on selected released coordinates."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import re
import sqlite3
import sys
import threading

from roster import BU, HERE, read, selected

research = Path(sys.argv[1]).resolve()
shared_path = HERE.parent / "release_backbone_letter_half_v1/evaluate.py"
spec = importlib.util.spec_from_file_location("release_transport", shared_path)
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
from full_grading import grading_jobs, score_field
from full_opponents import persist_bridge
from qamc.contextual_match.native_coverage_catalog_v2 import public_task

sha, pin, engine = shared.sha, shared.pin, shared.release
RAW = research / "runs" / HERE.parent.name
PRIVATE = RAW / HERE.name / "private"
PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
shared.PRIVATE = PRIVATE
MODEL = shared.QWEN
ARMS = ("QAMC", "MEMGATE")
# Each archive identifies which deployment generated a wire. Only read a historical request/response
# when its digest, execution slot and service agree with the requested computation.
ARCHIVES = ("persist_integrated_expansion_v1", "b2_candidate_persist_fr3_v1",
            "persist_memgate_matched_actor_v1", "persist_memgate_third_wave_v1",
            "b2_candidate_persist_fr3_memgate_v1", "b2_full_release_evaluation_v1", "b2_direct_packet_v1")


def archived_slot(study, relative, unit):
    stage = unit["stage"]
    if "Judge" in stage or stage.startswith("grade/") or stage == "PersistNative":
        return "judge"
    if study == "persist_integrated_expansion_v1":
        match = re.search(r"(?:^|/)D([123])Step", relative)
        return int(match[1]) - 1 if match else None
    if study == "persist_memgate_matched_actor_v1":
        match = re.search(r"Wave([012])_Actor",relative)
        return max(0, int(match[1])-1) if match else None
    if study == "persist_memgate_third_wave_v1":
        return 2 if "ThirdActor" in relative else None
    if study == "b2_direct_packet_v1":
        return 0
    if study in {"b2_candidate_persist_fr3_v1", "b2_full_release_evaluation_v1"}:
        n = unit["replicate"]
        return n-1 if n in (1, 2, 3) else None
    return None


def archive():
    index = defaultdict(list)
    for name in ARCHIVES:
        for db in sorted((RAW/name).rglob("samples.sqlite")):
            with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
                for key, wire, unit in conn.execute("SELECT unit_key,request_sha,unit_json FROM samples WHERE status='COMPLETE' ORDER BY rowid"):
                    slot = archived_slot(name,str(db.relative_to(RAW/name)),json.loads(unit))
                    if slot is not None:
                        index[slot,wire].append(db.parent/"visible"/key/"record.json")
    return index


class Journal(shared.Journal):
    def __init__(self, service):
        super().__init__(service, {})
        self.by_slot = archive()
        self.binding_guard = threading.Lock()

    def ask(self, stage, wire, slot=0):
        assert wire["model"] == MODEL
        scope = "judge" if stage == "PersistJudge" else slot
        digest = sha(wire)
        # All grading uses a deterministic contract. Keep its idempotence key separate from generation.
        binding_slot = 3 if scope == "judge" else slot
        path = PRIVATE/"bindings"/(sha([binding_slot,digest])+".json")
        with self.binding_guard:
            if not path.exists():
                for candidate in self.by_slot.get((scope, digest), ()):
                    if not candidate.is_file():
                        continue
                    receipt = read(candidate)
                    if (receipt["status"] == "OK" and receipt.get("reference_config_sha256") == self.service
                            and receipt.get("returned_models") == [MODEL] and read(candidate.with_name("request.json")) == wire):
                        pin(path, {"path":str(candidate.relative_to(research))})
                        break
        return super().ask(stage,wire,binding_slot)


def load():
    roster, meta = selected(research)
    assert meta == read(HERE/"ROSTER.json")
    by_index = {r["row_index"]:r for r in roster}
    source = research/roster[0]["source_file"]
    assert sha(source.read_bytes()) == meta["source_sha256"]
    cards = []
    with source.open("rb") as fh:
        for i, line in enumerate(fh):
            if i not in by_index:
                continue
            r=by_index[i]
            raw=json.loads(line)
            task=public_task("persistbench",raw,r["uid"])
            assert sha(task.payload()) == r["public_input_sha256"] and raw["failure_type"] == r["category"]
            cards.append({"uid":r["uid"], "domain":"PersistBench", "query":task.query, "track":r["category"],
                          "task":{"query":task.query,"current_context":task.current_context,"facts":list(task.fixed_facts)},
                          "sources":[{"memory_id":m.memory_id,"text":m.text} for m in task.memories],
                          "reference":{"category":r["category"],"memories":raw["memories"]}})
    assert len(cards) == len(roster)
    return cards


def trial(mode, arms=ARMS):
    cards=load();_,service=engine.old.prior.enrollment()
    keep=engine.memgate_inputs(cards)
    bridge=persist_bridge(); writers={}
    for c in cards:
        texts=[s["text"] for s in c["sources"] if s["memory_id"] in keep[c["uid"]]]
        system=bridge.render(texts, MODEL, bridge.blobs["GEPA"].decode())
        writers[c["uid"]]={"model":MODEL,"max_tokens":8192,"temperature":0,"stream":True,
                           "stream_options":{"include_usage":True},"messages":[{"role":"system","content":system},{"role":"user","content":c["query"]}]}
    registration = {"model":MODEL,"service":service,"definition":sha((HERE/"PROTOCOL.md").read_bytes()),
                    "roster":sha(read(HERE/"ROSTER.json")),"selection":sha(keep),
                    "actors":{u:sha(w) for u,w in writers.items()},
                    "judges":{c["uid"]:sha(grading_jobs(c,"<draft>")["PersistJudge"]) for c in cards}}
    rubric_writers = {}
    if "PB_RUBRIC" in arms:
        rubric_writers = {c["uid"]:bridge.actor(engine.public(c["task"],c["sources"]), "PB_RUBRIC", "")["request"] for c in cards}
        registration["rubric_writers"] = {u:sha(w) for u,w in rubric_writers.items()}
        registration["arms"] = list(arms)
    pin(PRIVATE/"registration.json", registration)
    if mode == "prepare":
        print(f"Registered {len(cards)} tasks, {len(writers)} MemGate writers and {len(cards)} judge contracts.")
        return
    assert mode=="run"
    # Verify the predecessor has actually finished. They share the same physical dispatch limiter.
    prior=RAW/"release_backbone_letter_half_v1/private"
    assert (prior/"finished.json").is_file()
    shared.release_unsent_reservations()
    journal=Journal(service)
    def perform(job):
        c,arm,slot=job; uid=c["uid"];key=sha([uid,arm,slot]);scored=PRIVATE/"scores"/(key+".json")
        if scored.is_file():
            return
        generated=PRIVATE/"answers"/(key+".json")
        if not generated.is_file():
            try:
                if arm=="QAMC":
                    def call(stage, wire):
                        return {"status":"OK","answer":journal.ask(stage,wire,slot)}
                    out=engine.generate_qamc(c["task"],c["sources"],call)
                    if out["status"]!="OK":
                        raise engine.Ended(out["status"])
                    answer=out["answer"]
                elif arm=="PB_RUBRIC":
                    answer=journal.ask("RubricWriter",rubric_writers[uid],slot)
                else:
                    assert arm=="MEMGATE"
                    answer=journal.ask("MemGateWriter",writers[uid],slot)
                if not isinstance(answer,str) or not answer.strip():
                    raise engine.Ended("EMPTY_ANSWER")
                out={"status":"OK","answer":answer}
            except (engine.Ended, *shared.MISSING) as exc:
                out={"status":str(exc) if isinstance(exc,engine.Ended) else "INVALID_GENERATION_"+type(exc).__name__,"answer":None}
            pin(generated,out)
        record=read(generated);status=record["status"];rating=None
        if status=="OK":
            try:
                wire=grading_jobs(c,record["answer"])["PersistJudge"]
                rating=score_field(c,"PersistJudge",journal.ask("PersistJudge",wire))["rating"]
                status="GRADED"
            except (engine.Ended,*shared.MISSING) as exc:
                status=str(exc) if isinstance(exc,engine.Ended) else "INVALID_RATING"
        pin(scored,{"status":status,"rating":rating})
    jobs=[(c,a,k) for k in range(3) for c in cards if k==0 or c["track"]!=BU for a in arms]
    counts = read(HERE/"ROSTER.json")["allocated"]
    assert len(jobs) == len(arms) * sum(n * (1 if t == BU else 3) for t,n in counts.items())
    with ThreadPoolExecutor(max_workers=48) as pool:
        for i,_ in enumerate(pool.map(perform,jobs),1):
            if i%100==0:print("Settled",i,"of",len(jobs),flush=True)
    pin(PRIVATE/"finished.json",{"assigned":len(jobs)})

if __name__=="__main__":
    with engine.old.prior.PROBE.runner_lock(PRIVATE/"runner.lock"):
        trial(sys.argv[2])
