"""Resolve first-draw full-roster transfer with the original KEEP deliveries."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from runpy import run_path
import sys

import fixed_writer_trial as t
sys.path.insert(0, str(t.HERE))
from shared_scope_full_panel import assigned_rows
from serve_specialist import uses_specialist

read = t.read
pairs = read(t.HERE/"ALL_PAIR_FIXED_CONTROLS.json")["pairs"]
gains = {(r["task"],r["ignore"],r["applicable"]) for r in read(t.HERE/"GAIN_TRANSFER_RESULTS.json")["rows"]}
own = {(r["task"],r["task_history"]):r for r in read(t.HERE/"QWEN_WRITER_CORRECTION.json")["rows"]}
mapping = {(r["family"],r["inputs"]):r for r in assigned_rows()}
with redirect_stdout(StringIO()):
    cold = run_path(str(t.HERE/"verify_cold.py"))
run = t.ROOT/"qamc_p_all_pair_transfer_completion_v1"
private = run/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
rows = []
jobs = {track:{} for track in t.TRACKS}
for pair in pairs:
    family = pair["task"]
    k = (family,pair["applicable"])
    b = own[k]
    if (family,pair["ignore"],k[1]) in gains or any(v is not None and v != b["positions"] for v in b["scores"]["KEEP"]):
        continue
    row = {k:pair[k] for k in ("task","ignore","applicable","group")}
    rows.append(row)
    uid = mapping[k]["uid"]
    a = mapping[family,pair["ignore"]]["uid"]
    card = cold["cards"][uid]
    assert card["task"] == cold["cards"][a]["task"]
    if b["intervened"]:
        candidates = []
        for p in t.run.glob("Writer/visible/*/record.json"):
            m = read(p)
            if (m["unit"]["root_id"],m["unit"]["method"]) != (uid,"KEEP"):
                continue
            assert m["reference_config_sha256"] == t.pin["service"] and read(p.with_name("request.json")) == t.wires[uid]["KEEP"]
            candidates.append((m["status"],p))
        (status,p), = candidates
        if status != "OK":
            assert b["scores"]["KEEP"] == [None,None]
            row.update(origin="unresolved_writer", verdict="unknown")
            continue
        answer = read(p.with_name("response.json"))["answer"]
        row["origin"] = "intervened"
    else:
        assert uses_specialist(card["task"])
        if mapping[k]["cut"]:
            assert pair["FIGURE17_EMPTY"] in ("pass","fail")
            row.update(origin="identical_fixed_path",verdict=pair["FIGURE17_EMPTY"])
            continue
        if uid in cold["deliveries"]:
            _, answer = cold["deliveries"][uid]
        else:
            folder=t.ROOT/"cold_specialist_completion_v1"
            records=[p for p in folder.glob("Writer/visible/*/record.json") if read(p)["unit"]["root_id"]==uid]
            p,=records
            assert read(p)["status"]=="OK" and read(p.with_name("request.json"))==cold["missing_wires"][uid]
            answer=read(p.with_name("response.json"))["answer"]
        row["origin"] = "retained_specialist"
    assert answer and b["scores"]["KEEP"] == [b["positions"]]*2
    row.update(ignore_positions=cold["cards"][a]["positions"], crossed={})
    for track in t.TRACKS:
        wire=t.CORE.judge_wire_for(t.archive["cards"][a]["frames"][track],answer)
        jobs[track][a,str(len(rows)-1)]=dict(wire,model="qwen3.8-flash")
assert len(rows)==6
pin=dict(service=t.pin["service"],protocol="First-draw KEEP; resolve all remaining pairs; no retries",
         wires={k:t.sha(v) for k,v in ((k,[t.sha(w) for w in jobs[k].values()]) for k in jobs)},
         limits={k:len(v) for k,v in jobs.items()})
with t.probe.runner_lock(run/"runner.lock"):
    t.probe.freeze(private/"FROZEN.json",pin)
    cls=run_path(str(t.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=run,PRIVATE=private)
    dispatch=cls(pin)
    for track, js in jobs.items():
        replies=dispatch.stage(track,js,score=True)
        for key,reply in replies.items():
            row=rows[int(key[1])]
            grade=t.CROSS["score"](reply,row["ignore_positions"],track)
            value=(grade.get("match") or {}) if track=="DetailedJudge" else grade
            row["crossed"][track]=value.get("matched") if grade["status"]=="OK" else None
    for row in rows:
        if "crossed" in row:
            grades=list(row["crossed"].values())
            row["verdict"]="fail" if any(v is not None and v!=row["ignore_positions"] for v in grades) else "unknown" if None in grades else "pass"
    receipts=[read(p) for p in run.glob("*/visible/*/record.json")]
    out=dict(rows=rows,dispatch=dispatch.stats,physical=len(receipts),statuses=dict(Counter(r["status"] for r in receipts)),
             reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts))
    t.probe.freeze(private/"SETTLED.json",out)
    print(json.dumps(out,indent=2))
