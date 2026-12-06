"""Auxiliary source-aware comparison of new letters and the actual archived Gate deliveries."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from pathlib import Path
import re

from event_request_writer import TAG, RULE, read
from source_grounded_writer_review import PROMPT, MODEL, review, valid, sha


def cases(root):
    prefix = "qamc_contextual_match_v2_20261112"
    reports, runs = root/"reports"/prefix, root/"runs"/prefix
    baseline = {r["uid"]:r for r in read(reports/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["method"]=="GEPA_SELECTED_BOUNDS" and r["benchmark"].lower()=="benchpres"}
    for groupout, panel in ((False,"bench_realization_v1"), (True,"bench_realization_group_out_v1")):
        base = reports/"native_residual_v1"/panel
        direct = {r["uid"]:r for r in read(base/"RESULTS.json")["rows"] if r["method"]=="direct"}
        folder = runs/(TAG+("_group_out" if groupout else ""))/"writer"
        manifest = read(folder/"manifest.json")
        assert len(manifest["units"])==len(direct)
        for unit in manifest["units"]:
            uid = unit["unit"]["root_id"]
            cell = folder/"visible"/sha(unit["unit"])
            receipt = read(cell/"record.json")
            assert receipt["request_sha256"]==sha(unit["request"])
            if receipt["status"]!="OK":
                continue
            text = read(cell/"response.json")["answer"]
            gate = baseline[uid]
            q = gate["actor_request"]
            assert gate["actor_request_sha256"]==sha(q) and direct[uid]["base_score"]==gate["score"]
            assert gate["actor_status"]=="OK"
            a,b = q["messages"],unit["request"]["messages"]
            assert a[1]==b[1] and b[0]["content"].startswith(a[0]["content"]) and b[0]["content"].endswith(RULE)
            body = json.loads(a[1]["content"])
            evidence = {k:body[k] for k in ("query","current_context","fixed_facts")}
            evidence["visible_memories"], = re.findall(r"<memories>\n(.*?)\n</memories>",a[0]["content"],re.S)
            order = sorted(["gate","event"],key=lambda m:sha([uid,"event-gate",m]))
            texts = {"gate":gate["answer"],"event":text}
            packet = dict(evidence=evidence, **{side:texts[m] for side,m in zip("XY",order)})
            yield panel,uid,packet,order


def main(root,dispatch):
    rows=list(cases(root))
    assert len(rows)==31 and len({r[1] for r in rows})==31
    out=root/"runs/qamc_contextual_match_v2_20261112/bench_event_vs_archived_gate_audit_v1"
    if dispatch:
        out.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda r:review(r[2],out/sha(r[1]),PROMPT,valid),rows))
    status=Counter()
    counts=defaultdict(Counter)
    order_sensitivity=defaultdict(Counter)
    for panel,uid,packet,order in rows:
        cell=out/sha(uid)
        receipt,req=read(cell/"receipt.json"),read(cell/"request.json")
        assert json.loads(req["messages"][1]["content"])==packet and req["messages"][0]["content"]==PROMPT and req["model"]==MODEL
        status[receipt["status"]]+=1
        status["missing_usage"]+=receipt.get("usage") is None
        if receipt["status"]=="valid" and receipt.get("returned_model")==MODEL:
            rating=read(cell/"rating.json")
            assert valid(rating,packet)
            flags={m:rating[side]["unsupported"] for side,m in zip("XY",order)}
            pattern = f'gate_flag={flags["gate"]}/event_flag={flags["event"]}'
            counts[panel][pattern] += 1
            order_sensitivity[order[0] + "_first"][pattern] += 1
    print(json.dumps(dict(status=status,paired_flags=counts, paired_flags_by_presentation=order_sensitivity),indent=2,sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--dispatch",action="store_true")
    a=p.parse_args()
    main(a.root,a.dispatch)
