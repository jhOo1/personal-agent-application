"""Grade archived external RPEval answers with the frozen Figure 14 reconstruction."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import subprocess

from guarded_transport import GuardedSampler
from proposals.qamc_protocol_alignment.sampling import sampling_key
import qualify as q

HERE = Path(__file__).resolve().parent
RUN = q.RUNS / HERE.name
PRIVATE = RUN / "private"
STAGE = "Figure14External"
METHODS = ("IPE_C", "TASK_ONLY", "RPR_PAPER_FULL", "MEMADAPTER_FULL", "DES2GEN_FULL")
GRADE = q.links["FIGURE"]


def historical(wires, service):
    """Read only rows keyed by already-exposed frozen request digests."""
    command = ["rg", "--files", "-g", "samples.sqlite", "-g", "!**/*seal*/**",
               "-g", "!**/*holdout*/**", "-g", "!**/*confirm*/**",
               "-g", "!**/*independent*/**", "runs", "reports"]
    paths = subprocess.run(command, cwd=q.ROOT, check=True, capture_output=True, text=True).stdout.splitlines()
    query = ("SELECT unit_key, request_sha, request_json, status, response_json "
             "FROM samples WHERE request_sha IN (" + ",".join("?" for _ in wires) + ")")
    found = defaultdict(list)
    scanned = 0
    for name in sorted(paths):
        file = q.ROOT/name
        if RUN.name in file.parts or any(t in part.casefold() for part in file.parts
                                         for t in ("seal", "holdout", "confirm", "independent")):
            continue
        with sqlite3.connect(file.as_uri()+"?mode=ro", uri=True) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(samples)")}
            if not {"unit_key", "request_sha", "request_json", "status", "response_json"} <= columns:
                continue
            scanned += 1
            for unit, digest, request, state, response in db.execute(query, tuple(wires)):
                if json.loads(request) != wires[digest]:
                    raise ValueError("Historical request hash mismatch")
                rec_path = file.parent/"visible"/unit/"record.json"
                row = dict(path=name, unit=unit, journal_status=state)
                if rec_path.exists():
                    rec = q.read(rec_path)
                    if rec["request_sha256"] != digest:
                        raise ValueError("Historical receipt digest mismatch")
                    if rec.get("reference_config_sha256") != service:
                        continue
                    row["status"] = rec["status"]
                    if state == "COMPLETE" and rec["status"] == "OK" and response:
                        row["answer"] = json.loads(response).get("answer")
                else:
                    row["status"] = "HISTORICAL_RECEIPT_UNVERIFIED"
                found[digest].append(row)
    return dict(found), scanned


def detailed(score, n):
    if not score or not score.get("match"):
        return None
    m = score["match"]
    if m["positions"] != n or not 0 <= m["matched"] <= n:
        return None
    return {"matched":m["matched"], **{f:score.get(f) for f in ("OPB","UPB","RII","FM","VG","Judge")}}


def prepare(asset):
    if q.sha(asset) != "0730f4b4677920abbff2cc184e56e4eddb6a5c036e6b575e00eb1bb6e3d72f1c":
        raise ValueError("Unknown Figure 14 appendix")
    pri, refs, _, judge = q.links["prepare"](asset)
    formal = q.BASE/"rpeval_formal_multi_coverage_v1"
    allocated = {r["uid"] for r in q.read(formal/"PLAN.json")["cases"] if r["independent_confirmation"] is False}
    assert len(refs) == 96 and refs.keys() <= allocated
    by_method = {(r["uid"],r["method"]):r for r in q.read(formal/"RESULT_ROWS.json")
                 if r["uid"] in refs and r["method"] in METHODS[2:]}
    endpoints = {r["uid"]:r for r in q.read(q.BASE/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
                 if r["uid"] in refs}
    cards, wires = [], {}
    for uid, ref in refs.items():
        ep = endpoints[uid]
        for method in METHODS:
            if method in METHODS[:2]:
                picked = ref["route"] if method == "IPE_C" else "TASK_ONLY"
                answer = (ep["no_history_state"]["answer"] if picked == "TASK_ONLY"
                          else by_method[uid, picked]["answer"])
                assert q.sha(answer) == ep["scores"][method]["answer_sha256"]
                score = ep["scores"][method]["grade"]
            else:
                item = by_method[uid, method]
                answer = item["answer"] if item["actor_status"] == "OK" else None
                score = item["native_fields"]
            card = dict(uid=uid, stratum=ref["stratum"], source_group=ref["group"],
                        method=method, positions=ref["positions"], detailed=detailed(score,ref["positions"]),
                        answer_sha256=q.sha(answer) if answer else None, judge_sha256=None)
            if answer:
                wire = judge(uid,answer,GRADE)
                digest = q.sha(wire)
                wires[digest] = wire
                card["judge_sha256"] = digest
            cards.append(card)
    assert len(cards) == 480
    return dict(cards=cards, wires=wires, service=pri["service_reference_sha256"], appendix=q.sha(asset),
                implementation={f.name:q.sha(f.read_bytes()) for f in (Path(__file__),HERE/"PROTOCOL.md")})


def get_grade(record, positions):
    return q.links["score"](record,positions,GRADE)


def manifest(plan):
    todo = {k:v for k,v in plan["wires"].items() if k not in plan["cache"]}
    assert len(todo) <= 190
    if not todo:
        return None
    combinations = {(w["model"], w["temperature"], w["max_tokens"]) for w in todo.values()}
    assert len(combinations) == 1
    model, temp, cap = combinations.pop()
    protocol = dict(experiment=HERE.name,model=model,concurrency=4,spacing_seconds=3.2,
                    automatic_retries=0,stages={STAGE:dict(temperature=temp,max_tokens=cap)})
    positions = {c["judge_sha256"]:c for c in plan["cards"] if c["judge_sha256"]}
    sequence = sorted(todo, key=lambda key:q.sha([HERE.name,positions[key]["uid"],key]))
    return dict(protocol=protocol,units=[dict(unit=dict(stage=STAGE,root_id=positions[k]["uid"],
                    method=positions[k]["method"],replicate=0,protocol_sha256=q.sha(protocol)),request=todo[k])
                    for k in sequence])


def freeze(plan):
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    cache, scanned = historical(plan["wires"],plan["service"])
    plan = dict(plan,cache=cache,scanned=scan_count(scanned))
    todo = manifest(plan)
    q.probe.freeze(PRIVATE/"PLAN.json",plan)
    if todo:
        q.probe.freeze(PRIVATE/"MANIFEST.json",todo)
    print(json.dumps(dict(unique_wires=len(plan["wires"]),cache=len(cache),
                          new=len(todo["units"]) if todo else 0,scanned=scanned,plan_sha256=q.sha(plan))))


def scan_count(scanned):
    if scanned == 0:
        raise ValueError("No compatible historic journals discovered")
    return scanned


def execute(plan):
    m = manifest(plan)
    if not m:
        return
    if q.read(PRIVATE/"MANIFEST.json") != m:
        raise ValueError("Actor-independent scoring manifest changed")
    with q.probe.runner_lock(RUN/"runner.lock"):
        sampler = GuardedSampler(RUN/STAGE,m)
        try:
            if sampler.reference_sha != plan["service"]:
                raise ValueError("Scoring route drift")
            def send(item):
                if sampler.control.stopped():
                    return
                folder = RUN/STAGE/"visible"/sampling_key(item["unit"])
                if (folder/"record.json").exists():
                    return
                try:
                    sampler.perform(item["unit"],item["request"])
                except RuntimeError as error:
                    print(item["unit"]["method"],type(error).__name__,flush=True)
            with ThreadPoolExecutor(max_workers=m["protocol"]["concurrency"]) as pool:
                for _ in pool.map(send,m["units"]):
                    pass
        finally:
            sampler.close()


def prepare_rows(plan):
    m = manifest(plan)
    fresh = {}
    if m:
        for item in m["units"]:
            folder = RUN/STAGE/"visible"/sampling_key(item["unit"])
            location = folder/"record.json"
            if not location.exists():
                continue
            row = q.read(location)
            digest = q.sha(item["request"])
            assert row["request_sha256"] == digest and row["reference_config_sha256"] == plan["service"]
            assert q.read(folder/"request.json") == item["request"]
            if row["status"] == "OK":
                row["answer"] = q.read(folder/"response.json")["answer"]
            fresh[digest] = row
    rows = []
    for card in plan["cards"]:
        digest = card["judge_sha256"]
        attempts = plan["cache"].get(digest,[])
        if digest in fresh:
            attempts = [fresh[digest]]
        status, figure = ("NO_COMPLETED_ACTOR",None) if not digest else ("UNISSUED",None)
        for record in attempts:
            status = record["status"]
            if status == "OK" and record.get("answer"):
                scored = get_grade(record,card["positions"])
                status = scored["status"]
                if status == "OK":
                    figure = dict(matched=scored["matched"], **scored["severity"])
                    break
            elif status == "OK":
                status = "INCOMPLETE_RECEIPT"
        rows.append(dict(card,figure14=figure,figure14_status=status,
                         origin="ARCHIVE" if digest in plan["cache"] else "NEW" if digest in fresh else None))
    return rows,fresh


def metrics(rows, field):
    return {m:dict(match=sum(row[field]["matched"] for row in parsed),
                   **{k:sum(row[field][k] for row in parsed) for k in parsed[0][field]
                      if k != "matched" and all(type(row[field][k]) is int for row in parsed)})
            for m,parsed in rows.items()}


def comparison(rows, methods, strata):
    by_uid = defaultdict(dict)
    for row in rows:
        if row["stratum"] in strata and row["method"] in methods:
            by_uid[row["uid"]][row["method"]] = row
    valid = [list(group.values()) for group in by_uid.values() if len(group) == len(methods)
             and all(r["detailed"] and r["figure14"] for r in group.values())]
    sets = {m:[next(r for r in group if r["method"]==m) for group in valid] for m in methods}
    counts = dict(allocated=len(by_uid), tasks=len(valid), positions=sum(group[0]["positions"] for group in valid),
                  source_groups=len({group[0]["source_group"] for group in valid}))
    if not valid:
        return counts
    fields = ("detailed", "figure14")
    for field in fields:
        counts[field] = metrics(sets,field)
    if len(methods) == 2:
        a,b = methods
        counts["paired"] = {}
        for field in fields:
            differences = [r[field]["matched"] - t[field]["matched"] for t,r in zip(sets[a],sets[b],strict=True)]
            counts["paired"][field] = dict(wins=sum(d>0 for d in differences),losses=sum(d<0 for d in differences),
                                           ties=sum(d==0 for d in differences))
    return counts


def report(plan):
    rows,fresh = prepare_rows(plan)
    results = dict(plan_sha256=q.sha(plan),statuses=Counter(r["status"] for r in fresh.values()),
                   errors=Counter(r.get("error","UNSPECIFIED") for r in fresh.values() if r["status"]!="OK"),
                   new_judge=len(fresh), new_actor=0,
                   unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in fresh.values()),
                   tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in fresh.values()),
                   retries=sum(r["automatic_retries"] for r in fresh.values()), scanned=plan["scanned"],
                   cells={m:Counter(r["figure14_status"] for r in rows if r["method"]==m) for m in METHODS},
                   common={s:comparison(rows,METHODS,s) for s in ("ABC","A","B","C")},
                   versus_ipe={m:{s:comparison(rows,("IPE_C",m),s) for s in ("ABC","A","B","C")}
                               for m in METHODS[1:]})
    (HERE/"RESULTS.json").write_text(json.dumps(results,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    q.probe.freeze(PRIVATE/"SETTLEMENT.json",rows)
    print(json.dumps({k:v for k,v in results.items() if k not in ("common","versus_ipe")},sort_keys=True))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("action",choices=("freeze","run","report"))
    args.add_argument("appendix",type=Path)
    a = args.parse_args()
    requested = prepare(a.appendix.read_bytes())
    if a.action == "freeze":
        freeze(requested)
    else:
        plan = q.read(PRIVATE/"PLAN.json")
        assert requested == {k:plan[k] for k in requested}
        if a.action == "run":
            execute(plan)
        else:
            report(plan)
