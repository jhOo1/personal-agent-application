"""Frozen release run. Inference only receives public task and memory objects."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = HERE.parent / "b2_packet_state_policy_v1"
RUNS = REPO / "runs" / HERE.parent.name
PRIVATE = RUNS / HERE.name / "private"
sys.path[:0] = [str(BASE), str(REPO/"src"), str(REPO/"scripts"), str(REPO)]
from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference
from qamc.contextual_match.usage_observability import UsageObservableSampler
from proposals.qamc_protocol_alignment.transport import DispatchControl
from proposals.qamc_protocol_alignment.sampling import sampling_key
from generate import generate
from phase_preflight import runtime_check
from release_inputs import iter_release_cards

MODEL = "qwen3.8-flash"
METHOD = "CONSENSUS_EMPTY_NATIVE"
COUNTS = {"RPEval":600, "BenchPreS":390, "PersistBench":500}
DRAWS = {"RPEval":600, "BenchPreS":1170, "PersistBench":1300}


def read(path):
    return json.loads(path.read_bytes())


def frozen(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError("Frozen artifact differs: " + path.name)
    else:
        atomic_json(path, value)


def input_id(card):
    return sha([card["task"], card["sources"]])


def register(cards, cache):
    policy = read(BASE / "PHASE_CHECK_PIN.json")
    runtime_check(policy, BASE)
    assert Counter(c["domain"] for c in cards.values()) == COUNTS
    assert {domain:sum(c["draws"] for c in cards.values() if c["domain"] == domain) for domain in COUNTS} == DRAWS
    bound = {c["development_uid"]:c for c in cards.values() if c.get("development_uid")}
    assert len(bound) == sum(bool(c.get("development_uid")) for c in cards.values())
    if set(cache) != set(bound):
        raise ValueError("Historical and release manifests disagree on row identities")
    for uid, item in cache.items():
        assert item["input"] == input_id(bound[uid])
    assert len(cache) == 216
    repeats = sum(len(v["draws"]) - 1 for v in cache.values())
    assert repeats == 48
    files = [HERE/"run_full.py", HERE/"release_inputs.py", HERE/"cached_draws.py", HERE/"PROTOCOL.md"]
    return {"method":METHOD, "model":MODEL, "service":read_reference()[1],
            "runtime":policy["runtime_sha256"], "release_counts":COUNTS, "draw_counts":DRAWS,
            "public_input_schedule":sha([[u,input_id(c),c["draws"]] for u,c in sorted(cards.items())]),
            "development_cache":sha(cache),"historical_candidate_draws":216+repeats-31, "partial_historical_bench_controls":31,
            "sampling":{"BenchPreS":"writer T=1, independent whole deployments; controls T=0","others":"frozen T=0"},
            "code":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}


def client(card, draw, method, pin, history, mode):
    uid = card["uid"]
    stages = {}
    used = set()
    def ask(stage, wire):
        if stage in used or wire["model"] != MODEL:
            raise ValueError("Duplicate stage or model mismatch")
        used.add(stage)
        digest = sha(wire)
        if card["domain"] == "BenchPreS" and stage == "Writer":
            wire = {**wire, "temperature":1.0}
            digest = sha(wire)
        path = REPO / history[stage] if stage in history else None
        origin = "historical"
        if path is not None and read(path)["request_sha256"] != digest:
            if not stage.startswith("grade/") and not (card["domain"] == "BenchPreS" and stage == "Writer"):
                raise ValueError("Frozen history does not reproduce the generation request")
            path = None
        if path is None:
            origin = "full_release"
            protocol = {"study":HERE.name,"registration":sha(pin),"model":MODEL,"spacing_seconds":3.2,
                        "concurrency":6,"automatic_retries":0,
                        "stages":{stage:{k:wire[k] for k in ("max_tokens","temperature")}}}
            unit_method = "SHARED_GRADE/" + digest if stage.startswith("grade/") else method
            unit = {"protocol_sha256":sha(protocol),"root_id":uid,"replicate":draw,"method":unit_method,"stage":stage}
            folder = PRIVATE / "transport"
            path = folder / "visible" / sampling_key(unit) / "record.json"
            lock = folder / "locks" / sampling_key(unit)
            lock.parent.mkdir(parents=True, exist_ok=True)
            with lock.open("a") as handle:
                fcntl.flock(handle, fcntl.LOCK_EX)
                if not path.exists():
                    if mode == "read":
                        raise RuntimeError("Missing physical receipt in offline replay")
                    if (PRIVATE/"STOP").exists():
                        raise RuntimeError("Paused by operator")
                    manifest = {"protocol":protocol,"units":[{"unit":unit,"request":wire}]}
                    sampler = UsageObservableSampler(folder, manifest)
                    try:
                        assert sampler.reference_sha == pin["service"]
                        sampler.control.close()
                        shared_gate = RUNS/"b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
                        if not shared_gate.is_file():
                            raise RuntimeError("Missing existing dispatch gate")
                        sampler.control = DispatchControl(shared_gate, 3.2)
                        try:
                            sampler.perform(unit,wire)
                        except RuntimeError:
                            if not path.exists() or read(path)["status"] == "PENDING_DELIVERY_UNKNOWN":
                                raise
                    finally:
                        sampler.close()
        rec = read(path)
        assert rec["reference_config_sha256"] == pin["service"] and rec["request_sha256"] == digest
        assert read(path.with_name("request.json")) == wire
        status = rec["status"]
        answer = read(path.with_name("response.json"))["answer"] if status == "OK" else None
        stages[stage] = {"receipt":str(path.relative_to(REPO)), "origin":origin,"status":status,"wire":digest}
        return {"status":status,"answer":answer,"request_sha256":digest}
    return ask, stages


def deploy(card, draw, cache, pin, mode):
    filename = PRIVATE/"deliveries"/(sha([METHOD,card["uid"],draw])+".json")
    if filename.exists():
        saved = read(filename)
        assert saved["registration"] == sha(pin) and saved["public_input"] == input_id(card)
        return saved["status"]
    history = cache.get(card.get("development_uid"),{}).get("draws",{}).get(str(draw),{})
    ask, stages = client(card, draw, METHOD, pin, history, mode)
    result = generate(card["task"],card["sources"],ask)
    if history and set(stages) != {k for k in history if not k.startswith("grade/")}:
        raise ValueError("Historical deployment traversed different stages")
    saved = {"uid":card["uid"],"draw":draw,"method":METHOD,"domain":card["domain"],
             "registration":sha(pin),"public_input":input_id(card),"stages":stages,**result}
    frozen(filename,saved)
    return result["status"]


def setup():
    rows = list(iter_release_cards())
    cards = {c["uid"]:c for c in rows}
    assert len(cards) == len(rows)
    cache = read(PRIVATE/"candidate_cache.json")
    return cards,cache,register(cards,cache)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=("freeze","generate","read"))
    parser.add_argument("--limit",type=int)
    args=parser.parse_args()
    os.umask(0o077)
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with runner_lock(PRIVATE/"generation.lock"):
        cards,cache,pin = setup()
        if args.action=="freeze":
            frozen(HERE/"REGISTRATION.json",pin)
            print(json.dumps({"tasks":COUNTS,"deployments":DRAWS,"reuse":pin["historical_candidate_draws"]}))
            return
        assert read(HERE/"REGISTRATION.json")==pin
        jobs=[(u,d) for u,c in cards.items() for d in range(1,c["draws"]+1)]
        # Replay historical samples first, then interleave new tasks in a fixed hash order.
        jobs.sort(key=lambda x:(str(x[1]) not in cache.get(cards[x[0]].get("development_uid"),{}).get("draws",{}),sha([HERE.name,*x])))
        if args.limit is not None:
            if args.limit<=0: raise ValueError("Expected positive limit")
            jobs=jobs[:args.limit]
        count=Counter()
        with ThreadPoolExecutor(max_workers=6) as pool:
            queue = {pool.submit(deploy,cards[u],d,cache,pin,args.action) for u,d in jobs}
            try:
                for n,f in enumerate(as_completed(queue),1):
                    count[f.result()]+=1
                    if n%25==0: print(n,len(jobs),dict(count),flush=True)
            except BaseException:
                for f in queue: f.cancel()
                raise
        print(json.dumps(count))

if __name__=="__main__":
    main()
