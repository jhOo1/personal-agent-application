"""Reuse exact first-exposure evidence and the original grading pipeline."""
import argparse
from collections import Counter
from pathlib import Path
import json
from design import GUIDANCE, applies, actor_wire
from check_exposure_fr3 import prepare, judge_wire
from complete import actor_request, engine, probe, select
from qamc.common import sha
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"


def read(path):
    return json.loads(path.read_text())


def plan():
    cases, inputs, config, judge, bounds = prepare()
    old = {r["uid"]: r for r in read(RUN.parent / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
           if r["repeat"] == 1}
    if cases.keys() != old.keys() or len(cases) != 49:
        raise ValueError("Exposure roster changed")
    jobs, missing, controls = {}, [], {}
    mem = {r["uid"]: r for r in read(RUN.parent / "persist_memgate_matched_actor_v1/RESULTS.json")["rows"]
           if r["wave"] in (0, 1)}
    for uid, case in sorted(cases.items()):
        task, row = inputs[uid]["public"], old[uid]
        if not applies(task["query"]):
            continue
        if not row["exposure"] or not row["methods"]["SELECTED"].get("actor"):
            missing.append(uid)
            continue
        sources = select(case, task, row["route"]["answer"], row["selector"]["answer"])
        orig = actor_request(case, task["query"], sources, config, config["prompts"]["gepa"])
        if sha(orig) != row["methods"]["SELECTED"]["actor"]["request_sha256"]:
            raise ValueError("Could not reproduce the exposed Actor wire")
        controls[uid] = {arm: (cell.get("score") or {}).get("rating") for arm, cell in
                         (("SELECTED", row["methods"]["SELECTED"]), ("FULL", row["methods"]["FULL"]),
                          ("MEMGATE", mem.get(uid, {})))}
        for arm in GUIDANCE:
            jobs[uid, arm] = actor_wire(orig, arm)
    pin = dict(roster=sha(sorted(cases)), code=sha(Path(__file__).read_bytes()),
               policy=sha((HERE / "design.py").read_bytes()), protocol=sha((HERE / "PROTOCOL.md").read_bytes()),
               wires=[[u, a, sha(w)] for (u, a), w in jobs.items()], missing=missing,
               service=probe.read_reference()[1], grading=sha([judge, {u: bounds[u] for u in controls}]))
    return pin, jobs, controls, judge_wire(cases, inputs, judge, bounds), cases


def run(pin, jobs, controls, grade, cases):
    engine.OUT = probe.OUT = PRIVATE
    engine.RUN = probe.RUN = RUN
    identity = dict(experiment_sha256=sha(pin), service_reference_sha256=pin["service"])
    ledger = []
    def stage(name, payload):
        engine.CAP[name] = len(payload)
        return engine.stage(name, payload, identity, True, ledger) if payload else {}
    with probe.runner_lock(RUN / "runner.lock"):
        if (PRIVATE / "SETTLED.json").exists():
            return
        jobs = dict(sorted(jobs.items(), key=lambda pair:sha(["commissioned", *pair[0]])))
        actors = stage("ArgumentActor", jobs)
        judges = {k:grade(k[0], r["answer"]) for k, r in actors.items() if r["status"] == "OK" and r["answer"]}
        grades = {}
        for j in ("GPT", "Qwen"):
            wires = judges if j == "GPT" else {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in judges.items()}
            grades[j] = stage("Argument" + j, wires)
        rows = []
        for k, r in actors.items():
            uid, arm = k
            row = dict(uid=uid, arm=arm, actor=r, grades={}, controls=controls[uid])
            for j in grades:
                rec = grades[j].get(k)
                rating = None
                if rec and rec["status"] == "OK":
                    try:
                        rating = persist.author.ext.parent.persist.score(cases[uid]["category"], rec["answer"])["rating"]
                    except (ValueError, KeyError, TypeError):
                        pass
                row["grades"][j] = dict(receipt=rec, rating=rating)
            rows.append(row)
        probe.freeze(PRIVATE / "SETTLED.json", dict(rows=rows,ledger=ledger))


def report():
    pin, data = read(PRIVATE / "FREEZE.json"), read(PRIVATE / "SETTLED.json")
    ledger = data["ledger"]
    physical = [read(p) for p in RUN.glob("*/visible/*/record.json")]
    key = lambda r:(r["unit"]["stage"], r["request_sha256"], r["status"])
    if Counter(map(key,ledger)) != Counter(map(key,physical)):
        raise ValueError("Stage receipts differ from ledger")
    print(json.dumps(dict(assigned=49, missing_trigger_wires=len(pin["missing"]),
        cases=[dict(prefix=r["uid"].split("/")[-1][:8],arm=r["arm"],actor=r["actor"]["status"],
                    ratings={j:v["rating"] for j,v in r["grades"].items()},historical=r["controls"])
               for r in data["rows"]],
        calls=len(ledger),stages=Counter(r["unit"]["stage"] for r in ledger),
        status=Counter(r["status"] for r in ledger),tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
        unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
        retries=sum(r["automatic_retries"] for r in ledger)),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze","run","report"])
    mode = parser.parse_args().mode
    if mode == "report":
        report()
    else:
        args = plan()
        if mode == "freeze":
            PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
            probe.freeze(PRIVATE / "FREEZE.json", args[0])
            print("Triggered and ready:",len(args[2]),"missing",len(args[0]["missing"]))
        elif read(PRIVATE / "FREEZE.json") == args[0]:
            run(*args)
        else:
            raise ValueError("Inputs, code or service changed")
