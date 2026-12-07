"""Verify exact score requests for archived specialist answers in the development roster."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
from qamc.common import sha, parse_object

here = Path(__file__).resolve().parent
inv = run_path(str(here/"history_opportunity.py"))
archive, study = inv["archive"], inv["study"]
root = study["root"]
private = root/"strong_candidate_headroom_v1/private"
private.mkdir(parents=True, exist_ok=True, mode=0o700)
read, probe = study["read"], study["probe"]
wide = root/"figure17_memgate_wide_v1/private"
assert read(wide/"FROZEN.json")["service"] == study["service"]
requests = dict(archive["judges"])
specialists = set()
for u, method, answer in read(wide/"ANSWERS.json"):
    if u not in archive["wires"]:
        continue
    specialists.add(method)
    assert (u,method) not in requests
    frame = inv["cards"][u]["score_frames"]["DetailedJudge"]
    requests[u,method] = dict(study["CORE"].judge_wire_for(frame,answer),model="qwen3.8-flash")
assert len(specialists) == 3
by_hash = {sha(w):w for w in requests.values()}
found = dict(archive["grades"])
# Eligible for reuse only when the precise message and service match.
for name in ("figure17_memgate_wide_v1","b2_rpe_rp_qwen_rescore_v1","dominant_packet_contrast_v1",
             "dominant_packet_remainder_v1","source_balanced_release_crossover_v1","branch_transaction_dev_v1"):
    for p in (root/name).glob("Detailed*/visible/*/record.json"):
        r = read(p)
        h = r["request_sha256"]
        if h in by_hash and h not in found and r["reference_config_sha256"] == study["service"]:
            assert read(p.with_name("request.json")) == by_hash[h]
            found[h] = dict(status=r["status"],answer=read(p.with_name("response.json"))["answer"] if r["status"]=="OK" else None)
jobs = {(h,"grade"):w for h,w in by_hash.items() if h not in found}
pin = dict(service=study["service"], protocol=sha((here/"SPECIALIST_HEADROOM_PROTOCOL.md").read_bytes()),
           requests=sorted(by_hash), cached=sorted(found), limits={"Detailed":len(jobs)})
with probe.runner_lock(private.parent/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls = run_path(str(study["base"]/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=private.parent,PRIVATE=private)
        eng = cls(pin)
        fresh = eng.stage("Detailed",jobs)
        found.update({k[0]:v for k,v in fresh.items()})
        rows = []
        for u in archive["wires"]:
            c = inv["cards"][u]
            row = dict(positions=len(c["sources"]),stratum=c["stratum"],alternative=u in inv["pairs"],scores={})
            for m in (*study["arms"],*sorted(specialists)):
                grade = None
                if (u,m) in requests:
                    rec = found[sha(requests[u,m])]
                    if rec["status"] == "OK":
                        try:
                            obj = parse_object(rec["answer"])
                            count,n = map(int,obj["match"].split("/"))
                            if n==row["positions"] and 0<=count<=n and type(obj.get("full_match")) is bool:
                                grade = dict(count=count,full=obj["full_match"])
                        except (KeyError,TypeError,AttributeError,ValueError):
                            pass
                row["scores"][m]=grade
            rows.append(row)
        probe.freeze(private/"RESULT.json",dict(rows=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),
                     logical=len(requests),distinct=len(by_hash),fresh=len(fresh),status=Counter(r["status"] for r in eng.ledger),
                     tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in eng.ledger),unknown_usage=sum(not r.get("usage") for r in eng.ledger)))
    print(json.dumps(read(private/"RESULT.json"),indent=2))
