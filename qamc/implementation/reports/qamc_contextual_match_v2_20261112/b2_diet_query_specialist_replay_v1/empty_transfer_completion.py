"""Complete the sole eligible EMPTY transfer using archived original writer output."""
from runpy import run_path
import sys
import json
import fixed_writer_trial as t

sys.path.insert(0, str(t.HERE))
from shared_scope_full_panel import assigned_rows

read = t.read
grades = {(r["task"], r["task_history"]): r for r in read(t.HERE/"QWEN_WRITER_CORRECTION.json")["rows"]}
pairs = read(t.HERE/"ALL_PAIR_FIXED_CONTROLS.json")["pairs"]
eligible = []
for pair in pairs:
    b = grades[pair["task"], pair["applicable"]]
    if b["intervened"] and b["scores"]["EMPTY"] == [b["positions"]] * 2:
        eligible.append(pair)
pair, = eligible
mapping = {(r["family"],r["inputs"]):r["uid"] for r in assigned_rows()}
uid, other = (mapping[pair["task"],pair[side]] for side in ("applicable","ignore"))
cards = read(t.ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
assert cards[uid]["task"] == cards[other]["task"]
paths = []
for folder in (t.run, t.run.with_name(t.run.name+"_independent")):
    for path in folder.glob("Writer*/visible/*/record.json"):
        rec = read(path)
        if (rec["unit"]["root_id"],rec["unit"]["method"]) == (uid,"EMPTY"):
            assert rec["status"]=="OK" and rec["reference_config_sha256"]==t.pin["service"]
            assert read(path.with_name("request.json"))==t.wires[uid]["EMPTY"]
            paths.append(path)
path, = paths
answer = read(path.with_name("response.json"))["answer"]
run = t.ROOT/"qamc_p_empty_transfer_completion_v1"
private = run/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
wires = {s:dict(t.CORE.judge_wire_for(t.archive["cards"][other]["frames"][s],answer),
                model="qwen3.8-flash") for s in t.TRACKS}
pin = dict(service=t.pin["service"], limits={s:1 for s in wires}, wires={s:t.sha(w) for s,w in wires.items()})
with t.probe.runner_lock(run/"runner.lock"):
    t.probe.freeze(private/"FROZEN.json",pin)
    cls=run_path(str(t.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=run,PRIVATE=private)
    dispatch=cls(pin)
    positions=grades[pair["task"],pair["ignore"]]["positions"]
    counts={}
    for stage,wire in wires.items():
        key=(other,"EMPTY_CROSS")
        reply=dispatch.stage(stage,{key:wire},score=True)[key]
        grade=t.CROSS["score"](reply,positions,stage)
        value=grade.get("match",{}) if stage=="DetailedJudge" else grade
        counts[stage]=value.get("matched") if grade["status"]=="OK" else None
    records=[read(p) for p in run.glob("*/visible/*/record.json")]
    result=dict(pair={k:pair[k] for k in ("task","ignore","applicable")},positions=positions,
        grades=counts,physical=len(records),reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
        statuses=[r["status"] for r in records],dispatch=dispatch.stats)
    t.probe.freeze(private/"SETTLED.json",result)
    print(json.dumps(result,indent=2))
