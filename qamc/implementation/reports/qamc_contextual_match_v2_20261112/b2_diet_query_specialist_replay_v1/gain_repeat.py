"""Repeat both original writer conditions on the prespecified conditional cohort."""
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
jobs = {(u, a): t.wires[u][a] for u in sorted(uids) for a in ("KEEP", "EMPTY")}
previous = Counter()
for folder in (t.run, t.run.with_name(t.run.name + "_independent")):
    for p in folder.glob("Writer*/visible/*/record.json"):
        m = t.read(p)
        k = (m["unit"]["root_id"], m["unit"]["method"])
        if k in jobs and m["reference_config_sha256"] == t.pin["service"] and m["request_sha256"] == t.sha(jobs[k]):
            previous[k] += 1
assert all(previous[k] == 1 for k in jobs), "Review surplus writer receipts before dispatch"
run = t.ROOT / "qamc_p_gain_repeat_v1"
private = run / "private"
private.mkdir(parents=True, mode=0o700, exist_ok=True)
pin = dict(service=t.pin["service"], study="conditional_gain_repeat", protocol=t.sha((t.HERE / "GAIN_REPEAT_PROTOCOL.md").read_text()),
           requests=t.sha([[*k,t.sha(w)] for k,w in jobs.items()]), limits={s:24 for s in ("Writer", *t.TRACKS)})
graded = t.ROOT / "qamc_p_fixed_writer_qwen_grading_v1"
with t.probe.runner_lock(run / "runner.lock"):
    t.probe.freeze(private / "FROZEN.json", pin)
    engine = t.run_path(str(t.HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    engine.__init__.__globals__.update(RUN=run, PRIVATE=private)
    dispatch = engine(pin)
    outputs = dispatch.stage("Writer", jobs)
    # The lower transport layer can coalesce identical wires across distinct tasks.
    # Preserve the first wave and issue the unallocated physical slots individually.
    physical_writers = {(e["unit"]["root_id"], e["unit"]["method"])
                        for e in t.read(private / "Writer_MANIFEST.json")["units"]}
    omitted = sorted(set(jobs) - physical_writers)
    for index, k in enumerate(omitted):
        tag = f"Writer_missing_{index}"
        dispatch.stage.__globals__["ENGINE"].CAP[tag] = 1
        outputs.update(dispatch.stage(tag, {k: jobs[k]}))
    result = {k:[] for k in jobs}
    reused = Counter()
    for track in t.TRACKS:
        wires = {k:dict(t.CORE.judge_wire_for(t.frames[k[0]][track], v["answer"]), model="qwen3.8-flash")
                 for k,v in outputs.items() if v["status"] == "OK"}
        needed = {t.sha(w) for w in wires.values()}
        cached = {}
        for p in sorted(graded.glob(track+"*/visible/*/record.json")):
            m=t.read(p)
            if m["request_sha256"] in needed and m["reference_config_sha256"] == pin["service"]:
                cached.setdefault(m["request_sha256"], dict(status=m["status"],answer=t.read(p.with_name("response.json"))["answer"] if m["status"]=="OK" else None))
        prior_experiment = set(cached)
        fresh = {}
        for is_recovery in (False, True):
            group = {k:w for k,w in wires.items() if (k in omitted) == is_recovery and t.sha(w) not in cached}
            # The earlier wave already issued scores for shared physical replies.
            # Read individual records for unaffected units and reuse identical requests.
            original_tag = private / f"{track}_MANIFEST.json"
            if original_tag.exists():
                for p in sorted((run / track).glob("visible/*/record.json")):
                    m = t.read(p)
                    if m["reference_config_sha256"] == pin["service"]:
                        cached.setdefault(m["request_sha256"], dict(status=m["status"], answer=t.read(p.with_name("response.json"))["answer"] if m["status"]=="OK" else None))
                group = {k:w for k,w in group.items() if t.sha(w) not in cached}
            if group:
                tag = track + ("_recovery" if is_recovery else "")
                dispatch.stage.__globals__["ENGINE"].CAP[tag] = 24
                fresh.update(dispatch.stage(tag, group))
        for k in jobs:
            score = None
            if k in wires:
                h=t.sha(wires[k])
                if h in prior_experiment:
                    reused[track]+=1
                rec = cached[h] if h in cached else fresh[k]
                g=t.CROSS["score"](rec,cards[k[0]]["positions"],track)
                if g["status"]=="OK":
                    score=(g["match"] if track=="DetailedJudge" else g).get("matched")
            result[k].append(score)
    rows = [dict(n=cards[u]["positions"],KEEP=result[u,"KEEP"],EMPTY=result[u,"EMPTY"]) for u in sorted(uids)]
    receipts = [t.read(p) for p in run.glob("*/visible/*/record.json")]
    writers = [m for m in receipts if m["unit"]["stage"].startswith("Writer")]
    assert Counter((m["unit"]["root_id"], m["unit"]["method"]) for m in writers) == Counter(jobs.keys())
    report=dict(rows=rows, physical_writer_slots=len(writers), repaired_empty_slots=len(omitted),
                by_stage=dict(Counter(m["unit"]["stage"] for m in receipts)),physical=len(receipts),statuses=dict(Counter(m["status"] for m in receipts)),
                reused=dict(reused),tokens=sum((m.get("usage") or {}).get("total_tokens",0) for m in receipts))
    t.probe.freeze(private/"INDEPENDENT_SETTLED.json",report)
    print(json.dumps(report,indent=2))
