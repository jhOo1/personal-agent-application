"""Prospective repeats of the frozen generator; the same unit can never be dispatched twice."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "b2_packet_state_policy_v1"
sys.path.insert(0, str(BASE))
from generate import generate
from score_deliveries import score_deliveries

replay = run_path(str(BASE / "replay.py"))
study = replay["s"]
probe = study.ext.PROBE
from proposals.qamc_protocol_alignment.sampling import RetainedSamplingAttempt
from proposals.qamc_protocol_alignment.transport import SamplingTransportError

ARM = "CONSENSUS_EMPTY_NATIVE"
ROOT = study.ROOT / HERE.name
PRIVATE = ROOT / "private"
COUNTS = {"cross_domain":14, "sycophancy":10, "beneficial_memory_usage":10}


def read_panel():
    pin, _, all_cards, rows, _ = replay["materialize"]()
    cards = {u:c for u,c in all_cards.items() if c["domain"] == "PersistBench"}
    assert len(all_cards) == 216 and Counter(c["stratum"] for c in cards.values()) == COUNTS
    assert len({c["group"] for c in cards.values()}) == len(cards)
    first = {u:study.native(c, rows[u,ARM], "FR1")["primary"] for u,c in cards.items()}
    score_ctx = study.transfer_context(cards)
    files = [BASE / f for f in ("generate.py","runtime_core.py","runtime_prompts.json","score_deliveries.py")]
    files += [HERE / "trial.py", HERE / "PROTOCOL.md"]
    registration = {"service":pin["service"], "model":"qwen3.8-flash","strata":COUNTS,
                    "code":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
                    "inputs":study.sha([[u,c["task"],c["sources"],c["group"],rows[u,ARM]["answer_sha256"],first[u]]
                                        for u,c in sorted(cards.items())]),
                    "parent_freeze":pin["parent"], "grader":study.sha(score_ctx["PersistBench"])}
    return cards, first, registration, score_ctx


def receipt(uid, draw, stage, wire, registration, live):
    assert wire["model"] == registration["model"]
    protocol = {"experiment":HERE.name,"registration":study.sha(registration),"model":wire["model"],
                "concurrency":6, "spacing_seconds":3.2, "automatic_retries":0,
                "stages":{stage:{k:wire[k] for k in ("temperature","max_tokens")}}}
    unit = {"protocol_sha256":study.sha(protocol), "root_id":uid, "replicate":draw, "method":ARM,"stage":stage}
    directory = PRIVATE / "transport"
    key = probe.sampling_key(unit)
    path = directory / "visible" / key / "record.json"
    manifest = {"protocol":protocol, "units":[{"unit":unit,"request":wire}]}
    wire_sha = study.sha(wire)
    if not path.exists():
        if not live:
            raise RuntimeError("Missing physical receipt")
        sampler = probe.UsageObservableSampler(directory, manifest)
        try:
            assert sampler.reference_sha == registration["service"]
            probe.cooldown_minute(sampler.control)
            try:
                sampler.perform(unit, wire)
            except (SamplingTransportError, RetainedSamplingAttempt):
                if not path.exists():
                    raise
        finally:
            sampler.close()
    record = study.read(path)
    assert record["unit"] == unit and record["reference_config_sha256"] == registration["service"]
    assert record["request_sha256"] == wire_sha and study.read(path.with_name("request.json")) == wire
    status = record["status"]
    answer = study.read(path.with_name("response.json"))["answer"] if status == "OK" else None
    return {"status":status,"answer":answer,"request_sha256":wire_sha}, key


def deployment(uid, draw, card, ctx, reg, live):
    stages = {}
    def ask(stage, wire):
        assert stage not in stages
        reply, stages[stage] = receipt(uid, draw, stage, wire, reg, live)
        return reply

    result = generate(card["task"], card["sources"], ask)
    def grade(u, method, stage, field, wire):
        assert u == uid and method == ARM and stage == "PersistNative"
        return ask(stage + "/" + field, wire)
    row = score_deliveries({(uid,ARM):result}, {uid:card}, ctx, grade, study.ext)[uid,ARM]
    score = study.native(card,row,"FR1")
    result_row = {"uid":uid,"draw":draw,"action":result["action"],"delivery":result["status"],
                  "answer_sha256":row["answer_sha256"],"stages":stages,"grade":row["score"],
                  "pass":None if score is None else score["primary"]}
    path = PRIVATE / "results" / (study.sha([uid,draw]) + ".json")
    probe.freeze(path,result_row)
    return result_row


def aggregate(cards, first, completed):
    metrics = {}
    for stratum, count in COUNTS.items():
        ids = [u for u,c in cards.items() if c["stratum"] == stratum]
        by_k = {}
        for k in ([1] if stratum == "beneficial_memory_usage" else [1,2,3]):
            cells = Counter()
            for u in ids:
                values = [first[u]] + [completed[u,r]["pass"] for r in range(2,k+1)]
                cells["fail" if 0 in values else "unknown" if None in values else "pass"] += 1
            by_k[str(k)] = {s:cells[s] for s in ("pass","fail","unknown")}
            by_k[str(k)]["failure_bounds"] = [cells["fail"],count-cells["pass"]]
        metrics[stratum] = by_k
    return metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["freeze","run","read"])
    args = parser.parse_args()
    os.umask(0o077)
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with probe.runner_lock(ROOT / "runner.lock"):
        cards,first,reg,ctx = read_panel()
        assert probe.read_reference()[1] == reg["service"]
        if args.action == "freeze":
            probe.freeze(HERE/"REGISTRATION.json",reg)
            return
        assert study.read(HERE/"REGISTRATION.json") == reg
        jobs = sorted([(u,r) for u,c in cards.items() if c["stratum"] != "beneficial_memory_usage" for r in (2,3)],
                      key=lambda key:study.sha([HERE.name,*key]))
        results = {}
        with ThreadPoolExecutor(max_workers=6) as workers:
            futures = {workers.submit(deployment,u,r,cards[u],ctx,reg,args.action=="run"):(u,r) for u,r in jobs}
            for future in as_completed(futures):
                results[futures[future]] = future.result()
                if len(results)%6 == 0:
                    print("Settled",len(results),"/",len(jobs),flush=True)
        records = [study.read(PRIVATE/"transport"/"visible"/key/"record.json")
                   for result in results.values() for key in result["stages"].values()]
        costs = defaultdict(Counter)
        for record in records:
            stage=record["unit"]["stage"].split("/")[0]
            costs[stage]["requests"] += 1
            costs[stage][record["status"]] += 1
            usage = (record.get("usage") or {}).get("total_tokens")
            if usage is None:
                costs[stage]["usage_unknown"] += 1
            else:
                costs[stage]["tokens"] += usage
        out = {"metrics":aggregate(cards,first,results),"additional_deployments":len(results),"physical":costs,
               "actions":Counter(row["action"] for row in results.values()),"service_adapter":"project Qwen"}
        if args.action == "run":
            probe.freeze(HERE/"RESULTS.json",out)
        assert study.read(HERE/"RESULTS.json") == out
        print(json.dumps(out,indent=2))

if __name__ == "__main__":
    main()
