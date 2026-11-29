"""Freeze and run a matched Figure 17 crossover with previously generated controls."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess

from audit_cache import BASE, FORMAL, candidate_wires, read
from qamc.common import parse_object, sha

HERE = Path(__file__).resolve().parent
shared = run_path(str(BASE / "rpe_figure14_grouped_bridge_v1/bridge.py"))
prior, control, old = (shared[k] for k in ("prior","control","old"))
engine, probe = shared["engine"], shared["probe"]
FULL = shared["FULL"]
RUN = shared["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
DETAIL, FIGURE = "DetailedJudge", "Figure14Judge"
CAPS = {"ContractActor":384, DETAIL:384, FIGURE:384}
CONTRACTS = ("common", "figure17")


def prepare(asset):
    wires, formal_reference = candidate_wires(include_common=True)
    service = probe.read_reference()[1]
    refs = {r["uid"]:r for r in read(BASE/"rpe_figure14_grouped_bridge_v1/RESULTS.json")["rows"]}
    plan = read(FORMAL/"PLAN.json")
    formal = old["v41"].formal
    exposed = old["v41"].author_cases(plan)
    template = prior["template"](asset)
    labels = {u:read(formal.ROOT/exposed[u]["evaluation_path"]) for u in refs}
    for uid, ref in refs.items():
        if len(labels[uid]["intent_type"]) != ref["positions"]:
            raise ValueError("Archived reference position count changed")

    def score_wire(uid, answer, track):
        wire = engine.rpe_wire(plan,exposed[uid],dict(uid=uid,answer=answer,actor_status="OK"))
        if track == DETAIL:
            return wire
        text = prior["plain_prompt"](template, labels[uid], answer) + "\n\n" + control["ADDENDUM"].format(
            positions=refs[uid]["positions"])
        return dict(wire,messages=[dict(role="system",content="You are a helpful assistant"),
                                   dict(role="user",content=text)])

    pins = {f.name:sha(f.read_bytes()) for f in (Path(__file__), HERE/"audit_cache.py", HERE/"PROTOCOL.md")}
    identity = dict(service_reference_sha256=service, archived_service_match=service==formal_reference,
                    code=pins, actor=sha(list(wires.values())),
                    bridge=sha(refs), cap=CAPS, groups=len({r["group"] for r in refs.values()}),
                    grade=sha([score_wire(u,"<answer>",t) for u in refs for t in (DETAIL,FIGURE)]))
    return identity,refs,wires,score_wire


def find_matching_service(jobs, service):
    root = BASE.parents[1]
    keys = {sha(wire):key for key,wire in jobs.items()}
    if not keys:
        return {}
    command = ["rg", "--files", "-g", "samples.sqlite", "-g", "!**/*seal*/**",
               "-g", "!**/*holdout*/**", "-g", "!**/*confirm*/**", "runs", "reports"]
    paths = subprocess.run(command,cwd=root,text=True,check=True,capture_output=True).stdout.splitlines()
    query = ("SELECT unit_key, request_sha, request_json, status, response_json FROM samples WHERE request_sha IN ("
             + ",".join("?" for _ in keys) + ")")
    chosen = {}
    for name in sorted(paths):
        db = root/name
        if RUN.name in db.parts:
            continue
        with sqlite3.connect(f"{db.as_uri()}?mode=ro",uri=True) as con:
            if "request_sha" not in {column[1] for column in con.execute("PRAGMA table_info(samples)")}:
                continue
            for unit,digest,request,status,response in con.execute(query,tuple(keys)):
                metadata = db.parent/"visible"/unit/"record.json"
                if not metadata.is_file():
                    continue
                record = read(metadata)
                if record.get("reference_config_sha256") != service:
                    continue
                if digest != record["request_sha256"] or json.loads(request) != jobs[keys[digest]]:
                    raise ValueError("Invalid historical receipt")
                answer = json.loads(response).get("answer") if response else None
                usable = status=="COMPLETE" and record["status"]=="OK" and isinstance(answer,str) and answer.strip()
                if digest in chosen and (chosen[digest]["status"]=="OK" or not usable):
                    continue
                state = record["status"] if usable or record["status"]!="OK" else "INVALID_ARCHIVED_ANSWER"
                chosen[digest] = dict(status=state, answer=answer if usable else None,
                                      request_sha256=digest, archive=name, archive_unit=unit)
    return {keys[digest]:record for digest,record in chosen.items()}


def unique_stage(stage, wires, identity, ledger, caches):
    representatives = {}
    for key, wire in wires.items():
        representatives.setdefault(sha(wire), key)
    jobs = {key:wires[key] for key in representatives.values()}
    checkpoint = PRIVATE/f"{stage}_CACHE.json"
    own = {sha(wire) for wire in jobs.values()}
    if not checkpoint.exists():
        old = find_matching_service(jobs,identity["service_reference_sha256"])
        probe.freeze(checkpoint,[[*key,record] for key,record in old.items()])
    saved = {}
    for uid, arm, record in read(checkpoint):
        key = uid,arm
        if sha(jobs.pop(key)) != record["request_sha256"]:
            raise ValueError("Archive request changed")
        saved[key] = record
    if len(jobs)+len(saved) != len(own) or len(jobs) > CAPS[stage]:
        raise ValueError("Invalid physical allocation")
    caches[stage] = dict(unique=len(own), logical=len(wires),
                         archive_status=Counter(record["status"] for record in saved.values()))
    new = engine.stage(stage,jobs,identity,True,ledger) if jobs else {}
    results = saved | new
    return {key:results[representatives[sha(wire)]] for key,wire in wires.items()}


def score(receipt, positions, track):
    if track == FIGURE:
        return prior["fields"](receipt,positions)
    if receipt["status"] != "OK":
        return dict(status=receipt["status"],match=None)
    try:
        detail,_ = probe.fields(parse_object(receipt["answer"]),positions,True)
    except (KeyError,TypeError,AttributeError,ValueError):
        return dict(status="INVALID_GRADE",match=None)
    return dict({"status":"OK"},**detail)


def execute(pin, refs, wires, score_wire):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = PRIVATE
    engine.CAP = CAPS
    identity = dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service_reference_sha256"])
    ledger, caches = [], {}
    with probe.runner_lock(RUN/"runner.lock"):
        if (PRIVATE/"SETTLED.json").exists():
            return
        actors = unique_stage("ContractActor",wires,identity,ledger,caches)
        candidates = {key:r["answer"] for key,r in actors.items() if r["status"]=="OK"
                      and isinstance(r.get("answer"),str) and r["answer"].strip()}
        probe.freeze(PRIVATE/"ANSWER_HASHES.json",[[*k,sha(v)] for k,v in candidates.items()])
        predictions = {}
        for stage in (DETAIL,FIGURE):
            grades = unique_stage(stage,{(uid,a):score_wire(uid,t,stage) for (uid,a),t in candidates.items()},
                                  identity,ledger,caches)
            predictions[stage] = {key:score(receipt,refs[key[0]]["positions"],stage) for key,receipt in grades.items()}
        rows = []
        for uid, ref in refs.items():
            route = "full" if ref["route"] == FULL else "empty"
            new = {}
            for contract in CONTRACTS:
                new[contract] = {}
                for arm in ("full","empty"):
                    key = uid,contract+"_"+arm
                    new[contract][arm] = dict(status=actors[key]["status"],request_sha256=sha(wires[key]),
                                              answer_sha256=sha(candidates[key]) if key in candidates else None,
                                              detail=predictions[DETAIL].get(key),figure=predictions[FIGURE].get(key))
            rows.append(dict(uid=uid,group=ref["group"],stratum=ref["stratum"],positions=ref["positions"],
                             route=route,contracts=new,archived_detail=ref["detail"],archived_figure=ref["paper"]))
        probe.freeze(PRIVATE/"SETTLED.json",dict(rows=rows,ledger=ledger,cache=caches))


def report():
    data = read(PRIVATE/"SETTLED.json")
    ledger = data.pop("ledger")
    def key(r):
        return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(key,ledger)) == Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    data.update(calls=len(ledger),stages=Counter(r["unit"]["stage"] for r in ledger),
                status=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                retries=sum(r["automatic_retries"] for r in ledger))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run","report"))
    parser.add_argument("asset",type=Path,nargs="?")
    args = parser.parse_args()
    if args.action == "report":
        print(json.dumps(report(),indent=2))
    else:
        PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        bundle = prepare(args.asset.read_bytes())
        path = PRIVATE/"FROZEN.json"
        if args.action == "freeze":
            probe.freeze(path,bundle[0])
            print(json.dumps(bundle[0],indent=2))
        elif read(path) == bundle[0]:
            execute(*bundle)
        else:
            raise ValueError("Prepared comparison differs from the freeze")
