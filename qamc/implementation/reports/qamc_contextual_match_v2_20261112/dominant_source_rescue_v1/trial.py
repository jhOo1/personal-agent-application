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
archive = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
service = read_reference()[1]
assert service == archive["service"]
parents = {}
for folder in ("dominant_packet_contrast_v1","dominant_packet_remainder_v1"):
    manifest = read(root/folder/"private/Writer_MANIFEST.json")
    for entry in manifest["units"]:
        unit = entry["unit"]
        parents.setdefault(unit["root_id"],{})[unit["method"]] = entry["request"]
assert len(parents) == 32
rp = run_path(str(reports/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](parents)
sys.path.insert(0,str(here.parent/"dominant_packet_contrast_v1"))
from candidate import narrow_writer

def restored_writer(full, ranks):
    union = {r["memory_id"] for r in ranks if "C" in (r["ipe_order"][0],r["mle_order"][0])}
    visible = json.loads(full["messages"][1]["content"])["history"]
    if all(s["memory_id"] in union for s in visible):
        return full
    first = {s["memory_id"]:("CAB" if s["memory_id"] in union else "ABC") for s in visible}
    return narrow_writer(full,first,first)

jobs, groups = {}, set()
for u,pair in sorted(parents.items()):
    ranks = rp[u]["aggregation"]
    maps = [{r["memory_id"]:r[k] for r in ranks} for k in ("ipe_order","mle_order")]
    assert narrow_writer(pair["KEEP"],*maps)==pair["NARROW"]
    restored = restored_writer(pair["KEEP"],ranks)
    if restored == pair["NARROW"]:
        continue
    jobs[u,"NARROW"] = pair["NARROW"]
    jobs[u,"RESTORE"] = restored
    groups.add(cards[u]["group"])
eligible = parents
run = root / here.name
private = run / "private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
assert jobs and len(set(map(sha,jobs.values()))) == len(jobs)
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
        rows = [dict(positions=cards[u]["positions"],narrow=metrics[u,"NARROW"],restore=metrics[u,"RESTORE"]) for u,a in jobs if a=="NARROW"]
        result = dict(eligible=len(eligible),groups=len(groups),tracks=TRACKS,rows=rows,
                      calls=len(dispatch.ledger),statuses=dict(Counter(r["status"] for r in dispatch.ledger)),
                      tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in dispatch.ledger))
        probe.freeze(private/"SETTLED.json",result)
print(json.dumps(read(private/"SETTLED.json"),indent=2))
