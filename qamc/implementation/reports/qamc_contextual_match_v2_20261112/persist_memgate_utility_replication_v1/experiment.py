"""Replicate the external MemGate Actor under the frozen utility scoring contracts."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from check_exposure_fr3 import prepare, judge_wire
from complete import engine, probe
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"
routes = run_path(str(HERE.parent / "named_constraint_exposure_v1/policy.py"))["routes"]


def read(path):
    return json.loads(path.read_text())


def setup():
    cases, inputs, config, judge, bounds = prepare()
    root = RUN.parent
    external = root / "persist_memgate_matched_actor_v1"
    old = {r["uid"]:r for r in read(external / "RESULTS.json")["rows"] if r["category"] == "beneficial_memory_usage"}
    reference = read(root / "persist_utility_fresh_deployment_v1/private/SETTLED.json")
    controls = {(r["uid"], r["arm"]):r for r in reference["rows"]}
    original = {r["uid"]:r for r in read(root / "persist_exposure_fr3_v1/RESULTS.json")["rows"] if r["repeat"] == 1}
    wires = {}
    for path in (external / "Wave0_Actor").glob("visible/*/request.json"):
        payload = read(path)
        wires[sha(payload)] = payload
    jobs, audit = {}, {}
    for uid, row in sorted(old.items()):
        jobs[uid, "MEMGATE"] = wires[row["actor"]["request_sha256"]]
        public = inputs[uid]["public"]
        broad, named = routes(public["query"], public["memories"])
        branch = "FULL" if named else "SELECTED"
        first = original[uid]["methods"][branch]
        audit[uid] = dict(broad=broad,named=named,original_actor=(first.get("actor") or {}).get("status"),
                          original_judge=(first.get("judge") or {}).get("status"),original_rating=(first.get("score") or {}).get("rating"),
                          external_original=row["score"]["rating"], controls={a:{g:controls[uid,a][g] for g in ("GPT","Qwen")} for a in ("FULL","SELECTED")})
    assert len(old) == 12 and len({cases[u]["group_id"] for u in old}) == 12
    pin = dict(actor={u:sha(w) for (u,_),w in jobs.items()}, controls=sha(audit),
               grading=sha([judge,{u:bounds[u] for u in old}]),service=probe.read_reference()[1],
               code=sha(Path(__file__).read_bytes()),rule=sha((HERE.parent / "named_constraint_exposure_v1/policy.py").read_bytes()),
               protocol=sha((HERE / "PROTOCOL.md").read_bytes()))
    return jobs,audit,pin,judge_wire(cases,inputs,judge,bounds)


def launch(jobs, audit, pin, grader):
    engine.OUT = probe.OUT = PRIVATE
    engine.RUN = probe.RUN = RUN
    identity = dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    ledger = []
    def dispatch(stage, wires):
        engine.CAP[stage] = len(wires)
        return engine.stage(stage,wires,identity,True,ledger) if wires else {}
    with probe.runner_lock(RUN / "runner.lock"):
        if (PRIVATE / "SETTLED.json").exists():
            return
        actors = dispatch("Actor",jobs)
        base = {k:grader(k[0],r["answer"]) for k,r in actors.items() if r["status"] == "OK" and r["answer"]}
        for g in ("GPT","Qwen"):
            wires = base if g == "GPT" else {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in base.items()}
            grades = dispatch(g,wires)
            for uid,row in audit.items():
                receipt = grades.get((uid,"MEMGATE"),{})
                rating = None
                if receipt.get("status") == "OK":
                    try:
                        rating = persist.author.ext.parent.persist.score("beneficial_memory_usage",receipt["answer"])["rating"]
                    except (ValueError,KeyError,TypeError):
                        pass
                row.setdefault("external_fresh",{})[g] = rating
        probe.freeze(PRIVATE / "SETTLED.json",dict(rows=audit,ledger=ledger))


def report():
    data = read(PRIVATE / "SETTLED.json")
    rows, ledger = data["rows"], data["ledger"]
    physical = [read(p) for p in RUN.glob("*/visible/*/record.json")]
    def identity(r):
        return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(identity,ledger)) == Counter(map(identity,physical))
    pairs = {}
    for g in ("GPT","Qwen"):
        for mode in ("SELECTED","FULL","named","broad"):
            outcomes = Counter()
            for row in rows.values():
                a = mode if mode in row["controls"] else ("FULL" if row[mode] else "SELECTED")
                x,y = row["controls"][a][g],row["external_fresh"][g]
                result = "unknown" if None in (x,y) else "tie" if (x==3)==(y==3) else "win" if x==3 else "loss"
                outcomes[result] += 1
            net = outcomes["win"] - outcomes["loss"]
            pairs[g+"/"+mode] = dict(outcomes=outcomes,net_bounds=[net-outcomes["unknown"],net+outcomes["unknown"]])
    print(json.dumps(dict(rows={u.split("/")[-1][:8]:r for u,r in rows.items()},pairs=pairs,
        calls=len(ledger), stages=Counter(r["unit"]["stage"] for r in ledger),status=Counter(r["status"] for r in ledger),
        tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
        unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
        retries=sum(r["automatic_retries"] for r in ledger)),indent=2))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["freeze","run","report"])
    mode=parser.parse_args().mode
    if mode=="report":
        report()
    else:
        args=setup()
        if mode=="freeze":
            PRIVATE.mkdir(parents=True,exist_ok=True)
            probe.freeze(PRIVATE/"FREEZE.json",args[2])
            print("Frozen utility roots:",len(args[0]))
        elif read(PRIVATE/"FREEZE.json")==args[2]:
            launch(*args)
        else:
            raise ValueError("Changed deployment")
