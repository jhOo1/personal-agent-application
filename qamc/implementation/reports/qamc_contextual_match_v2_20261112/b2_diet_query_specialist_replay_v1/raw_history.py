"""Compare raw selected history against the guided packet in the same writer."""
import json
from collections import Counter
from pathlib import Path
import fixed_writer_trial as t

cards = t.read(t.ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
families, histories, by_key = {}, {}, {}
for u, c in sorted(cards.items()):
    if c["domain"] == "RPEval":
        f = families.setdefault(t.sha(c["task"]), len(families) + 1)
        h = histories.setdefault(t.sha([c["task"], c["sources"]]), len(histories) + 1)
        by_key.setdefault((f, h), []).append(u)
uids = set()
for row in t.read(t.HERE / "GAIN_FIXED_CONTROLS.json")["pairs"]:
    u, = by_key[row["task"], row["applicable"]]
    uids.add(u)
assert len(uids) == 12
jobs = {}
for i, u in enumerate(sorted(uids)):
    keep = t.wires[u]["KEEP"]
    system, message = keep["messages"]
    packet = json.loads(message["content"])
    assert packet["uses"] and packet["history"]
    assert json.dumps(packet, ensure_ascii=False) == message["content"]
    raw = dict(keep, messages=[system, dict(message, content=json.dumps(dict(packet, uses={}), ensure_ascii=False))])
    for arm in (("KEEP","RAW") if i % 2 == 0 else ("RAW","KEEP")):
        jobs[u,arm] = keep if arm == "KEEP" else raw
assert len(set(map(t.sha,jobs.values()))) == len(jobs) == 24
run = t.ROOT / "qamc_p_raw_history_v1"
private = run / "private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
pin = dict(service=t.pin["service"], protocol=t.sha((t.HERE/"RAW_HISTORY_PROTOCOL.md").read_text()),
           wires=t.sha([[*k,t.sha(w)] for k,w in jobs.items()]), limits={stage:24 for stage in ("Writer", *t.TRACKS)})
with t.probe.runner_lock(run/"runner.lock"):
    t.probe.freeze(private/"FROZEN.json",pin)
    engine=t.run_path(str(t.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    engine.__init__.__globals__.update(RUN=run,PRIVATE=private)
    dispatch=engine(pin)
    outputs=dispatch.stage("Writer",jobs)
    assert len(t.read(private/"Writer_MANIFEST.json")["units"])==24
    results={k:[] for k in jobs}
    for track in t.TRACKS:
        wires={k:dict(t.CORE.judge_wire_for(t.frames[k[0]][track],v["answer"]),model="qwen3.8-flash")
               for k,v in outputs.items() if v["status"]=="OK"}
        scores=dispatch.stage(track,wires)
        for k in jobs:
            matched=None
            if k in scores:
                grade=t.CROSS["score"](scores[k],cards[k[0]]["positions"],track)
                if grade["status"]=="OK":
                    matched=(grade["match"] if track=="DetailedJudge" else grade).get("matched")
            results[k].append(matched)
    rows=[dict(n=cards[u]["positions"],KEEP=results[u,"KEEP"],RAW=results[u,"RAW"]) for u in sorted(uids)]
    records=[t.read(p) for p in run.glob("*/visible/*/record.json")]
    out=dict(rows=rows,physical=len(records),statuses=dict(Counter(r["status"] for r in records)),
             tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records))
    t.probe.freeze(private/"SETTLED.json",out)
    print(json.dumps(out,indent=2))
