"""Change evidence competition within the archived QAMC-P writer."""
import json
import sys
from collections import Counter
from pathlib import Path
from runpy import run_path

from wide_inventory import CORE, CROSS, RANK, TRACKS
from qamc.common import sha
from qamc.transport_helpers import read_reference

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
root = repo / "runs" / here.parent.name
reports = repo / "reports" / here.parent.name
read = RANK["PROBE"].read
source = root / "qamc_p_fixed_writer_history_v1/Writer/visible"
cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
archive = read(root / "figure17_memgate_wide_v1/private/FROZEN.json")
service = read_reference()[1]
assert service == archive["service"]
original = {}
for path in source.glob("*/record.json"):
    rec = read(path)
    if rec["unit"]["method"] == "KEEP":
        uid = rec["unit"]["root_id"]
        w = read(path.with_name("request.json"))
        assert sha(w) == rec["request_sha256"] and rec["reference_config_sha256"] == service
        original[uid] = w
assert len(original) == 58
rp = run_path(str(reports / "b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](original)
pilot = read(root/"dominant_packet_contrast_v1/private/Writer_MANIFEST.json")
prior = {m["unit"]["root_id"] for m in pilot["units"]}
assert len(prior)==12
jobs, groups, eligible = {}, set(), set()
for uid in sorted(original, key=lambda u: sha(["dominant-packet-v1",u])):
    wire = original[uid]
    system, user = wire["messages"]
    packet = json.loads(user["content"])
    ids = {r["memory_id"] for r in rp[uid]["aggregation"] if r["ipe_order"][0] == r["mle_order"][0] == "C"}
    history = [m for m in packet["history"] if m["memory_id"] in ids]
    if not 0 < len(history) < len(packet["history"]):
        continue
    eligible.add(uid)
    group = cards[uid]["group"]
    if uid in prior:
        continue
    groups.add(group)
    uses = packet["uses"].copy()
    assert set(uses) <= {"influence","grounding","expression"}
    ids = {m["memory_id"] for m in history}
    if "influence" in uses:
        lane = uses["influence"]
        positions = {k:v for k,v in lane["positions"].items() if k in ids}
        uses["influence"] = dict(lane, positions=positions)
    if "expression" in uses:
        assert isinstance(uses["expression"],dict)
        uses["expression"] = {k:v for k,v in uses["expression"].items() if k in ids}
    if "grounding" in uses:
        grounding = uses["grounding"]
        assert isinstance(grounding,list)
        uses["grounding"] = [s for s in grounding if (s if isinstance(s,str) else s["memory_id"]) in ids]
    narrowed = dict(packet, history=history, uses=uses)
    assert json.dumps(packet,ensure_ascii=False) == user["content"]
    jobs[uid,"KEEP"] = wire
    jobs[uid,"NARROW"] = dict(wire,messages=[system,dict(user,content=json.dumps(narrowed,ensure_ascii=False))])
run = root / here.name
private = run / "private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
assert len(eligible)==32 and len(jobs)==40
pin = dict(service=service, protocol=sha((here/"PROTOCOL.md").read_bytes()), jobs=sha([[*k,sha(v)] for k,v in jobs.items()]),limits={s:len(jobs) for s in ("Writer",*TRACKS)})
probe = RANK["PROBE"]
with probe.runner_lock(run/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        engine = run_path(str(reports/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=run,PRIVATE=private)
        dispatch = engine(pin)
        outputs = dispatch.stage("Writer",jobs)
        metrics = {k:[] for k in jobs}
        for track in TRACKS:
            wires = {k:dict(CORE.judge_wire_for(archive["cards"][k[0]]["frames"][track],v["answer"]),model="qwen3.8-flash") for k,v in outputs.items() if v["status"]=="OK"}
            scores = dispatch.stage(track,wires)
            for k in jobs:
                grade = CROSS["score"](scores[k],cards[k[0]]["positions"],track) if k in scores else {}
                value = (grade.get("match",{}) if track=="DetailedJudge" else grade) if grade.get("status")=="OK" else {}
                metrics[k].append(value.get("matched"))
        rows = [dict(positions=cards[u]["positions"],keep=metrics[u,"KEEP"],narrow=metrics[u,"NARROW"]) for u,a in jobs if a=="KEEP"]
        result = dict(eligible=len(eligible),groups=len(groups),tracks=TRACKS,rows=rows,
                      calls=len(dispatch.ledger),statuses=dict(Counter(r["status"] for r in dispatch.ledger)),
                      tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in dispatch.ledger))
        probe.freeze(private/"SETTLED.json",result)
print(json.dumps(read(private/"SETTLED.json"),indent=2))
