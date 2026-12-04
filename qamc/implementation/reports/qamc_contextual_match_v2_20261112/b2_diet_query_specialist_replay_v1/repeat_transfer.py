"""Cross-grade the second draw on every originally paired ignore history."""
from collections import Counter
import json
import fixed_writer_trial as t

read = t.read
root = t.ROOT
repeat = root / "qamc_p_gain_repeat_v1"
run = root / "qamc_p_repeat_transfer_v1"
private = run / "private"
private.mkdir(mode=0o700, parents=True, exist_ok=True)
cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
tasks, inputs, ids = {}, {}, {}
for u, c in sorted(cards.items()):
    if c["domain"] == "RPEval":
        f = tasks.setdefault(t.sha(c["task"]), len(tasks)+1)
        h = inputs.setdefault(t.sha([c["task"], c["sources"]]), len(inputs)+1)
        ids.setdefault((f,h), []).append(u)
answers = {}
for p in repeat.glob("Writer*/visible/*/record.json"):
    m = read(p)
    u = m["unit"]["root_id"]
    if m["unit"]["method"] == "KEEP":
        assert m["request_sha256"] == t.sha(t.wires[u]["KEEP"]) and u not in answers
        assert m["reference_config_sha256"] == t.pin["service"] and m["status"] == "OK"
        answers[u] = read(p.with_name("response.json"))["answer"]
settled = read(repeat / "private/INDEPENDENT_SETTLED.json")
assert settled == read(t.HERE/"GAIN_REPEAT_RESULTS.json") and len(answers)==12
own = dict(zip(sorted(answers), settled["rows"], strict=True))
first = read(t.HERE / "GAIN_TRANSFER_RESULTS.json")["rows"]
jobs = {track:{} for track in t.TRACKS}
rows = []
for i, r in enumerate(first):
    a, = ids[r["task"], r["ignore"]]
    b, = ids[r["task"], r["applicable"]]
    assert cards[a]["task"] == cards[b]["task"] and cards[a]["sources"] != cards[b]["sources"]
    assert cards[a]["stratum"]=="all_A" and cards[b]["stratum"]=="contains_C"
    assert own[b]["n"]==cards[b]["positions"] and None not in own[b]["KEEP"]
    rows.append(dict(group=r["group"], first=r["transferred"], applicable=own[b]["KEEP"],
                     applicable_n=own[b]["n"], ignore_n=cards[a]["positions"], ignore=[]))
    for track in t.TRACKS:
        w = t.CORE.judge_wire_for(t.archive["cards"][a]["frames"][track], answers[b])
        jobs[track][(a,str(i))] = dict(w,model="qwen3.8-flash")
pin = dict(service=t.pin["service"],protocol=t.sha((t.HERE/"REPEAT_TRANSFER_PROTOCOL.md").read_text()),
           limits={track:15 for track in jobs},wires={track:t.sha(list(map(t.sha,js.values()))) for track,js in jobs.items()})
with t.probe.runner_lock(run/"runner.lock"):
    t.probe.freeze(private/"FROZEN.json",pin)
    dispatch_cls = t.run_path(str(t.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_cls.__init__.__globals__.update(RUN=run,PRIVATE=private)
    dispatch = dispatch_cls(pin)
    for track, js in jobs.items():
        rep = {t.sha(w):k for k,w in js.items()}
        cache = {}
        for archive in (repeat,root/"qamc_p_gain_transfer_v1",root/"qamc_p_fixed_writer_qwen_grading_v1"):
            for p in sorted(archive.glob(track+"*/visible/*/record.json")):
                m=read(p); h=m["request_sha256"]
                if h in rep and m["reference_config_sha256"]==pin["service"]:
                    cache.setdefault(h,dict(status=m["status"],answer=read(p.with_name("response.json"))["answer"] if m["status"]=="OK" else None))
        fresh=dispatch.stage(track,{k:js[k] for h,k in rep.items() if h not in cache})
        cache.update({t.sha(js[k]):v for k,v in fresh.items()})
        for (a,i),w in js.items():
            g=t.CROSS["score"](cache[t.sha(w)],cards[a]["positions"],track)
            score=(g.get("match") or {}) if track=="DetailedJudge" else g
            rows[int(i)]["ignore"].append(score.get("matched") if g["status"]=="OK" else None)
    for r in rows:
        scores = list(zip(r["ignore"],[r["ignore_n"]]*2))+list(zip(r["applicable"],[r["applicable_n"]]*2))
        r["second"]="fail" if any(x is not None and x!=n for x,n in scores) else "unknown" if any(x is None for x,n in scores) else "pass"
    receipts=[read(p) for p in run.glob("*/visible/*/record.json")]
    out=dict(rows=rows,transition=dict(Counter(r["first"]+"/"+r["second"] for r in rows)),
             groups_pass_both=len({r["group"] for r in rows if r["first"]==r["second"]=="pass"}),
             physical=len(receipts),status=dict(Counter(r["status"] for r in receipts)),
             tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts))
    t.probe.freeze(private/"SETTLED.json",out)
    print(json.dumps({k:v for k,v in out.items() if k!="rows"}))
