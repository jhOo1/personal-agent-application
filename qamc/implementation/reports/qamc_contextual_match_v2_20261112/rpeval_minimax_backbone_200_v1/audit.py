"""Audit the actual initial receipts, without dispatching or exposing texts."""
from collections import Counter
import json
import sqlite3
import traceback

from recover import ORIGINAL, first, base, release, read, sha, RANKS, MEM, BAD_SCHEMA, runtime_core, MemAdapterBridge
import re

def main():
    reg = read(ORIGINAL/"registration.json")
    folder = ORIGINAL/"transport"
    stages, delivery, mode = Counter(), Counter(), Counter()
    with sqlite3.connect((folder/"samples.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        for key,unit in db.execute("select unit_key,unit_json from samples"):
            path = folder/"visible"/key/"record.json"
            if not path.exists():
                continue
            r = read(path)
            stages[(json.loads(unit)["stage"],r["status"],r.get("error") or "-")] += 1
            delivery[(r["status"],str(r.get("http_status")),str(r.get("finish_reason")))] += 1
            if r["status"]=="OK":
                mode[(read(path.with_name("response.json"))["model"],str(r.get("finish_reason")))] += 1
    gate = read(base.RAW/"rpeval_release_five_v1/private/gate.json")
    release.adapter=MemAdapterBridge(base.REPO/"literature/qamc_contextual_match_20261111/MemAdapter")
    counts, rank_formats = Counter(), Counter()
    for c in release.load_inventory():
        if c["uid"] not in reg["uids"]:
            continue
        task=release.public(c["task"],c["sources"])
        for arm in release.ARMS:
            key=sha([c["uid"],arm,0])+".json"
            ans = ORIGINAL/"answers"/key
            score = ORIGINAL/"scores"/key
            if not score.exists():continue
            status = read(ans)["status"]; graded = read(score)
            if status=="OK":
                counts[(arm,"judge",graded["status"])]+=1
                continue
            last, invalid = [], []
            def inspect(stage,wire):
                wire = dict(wire,model=first.MODEL)
                path=base.REPO/read(ORIGINAL/"bindings"/(sha([0,sha(wire)])+".json"))["path"]
                assert read(path.with_name("request.json")) == wire
                r=read(path);last[:]=[stage,r.get("error") or r["status"]]
                if r["status"]!="OK":raise release.Ended(r["status"])
                text=read(path.with_name("response.json"))["answer"]
                if stage in RANKS or stage in MEM:
                    try:
                        if stage in RANKS:runtime_core.rankings(task,release.parse_object(text))
                        else:release.adapter.parse(task,MEM[stage],text)
                    except BAD_SCHEMA as e:
                        reason=str(e)
                        if stage in RANKS:
                            try:
                                orders=[str(row.get("order","")).strip().upper() for row in release.parse_object(text)["rankings"]]
                                if any(len(o)==1 and o in "ABC" for o in orders):
                                    kind="short_rank"
                                elif all(re.fullmatch(r"[ABC](?:[\s,>→/-]*[ABC]){2}",o) for o in orders):
                                    kind="three_symbols_present"
                                else:kind="malformed_rank_or_id"
                            except BAD_SCHEMA:kind="invalid_envelope"
                            rank_formats[(arm,stage,kind)]+=1
                        else:kind="malformed_json" if "valid JSON" in reason else "schema_line_"+str(traceback.extract_tb(e.__traceback__)[-1].lineno)
                        invalid.append((stage,kind))
                return text
            try:release.generate(c,arm,inspect,None,gate[c["uid"]])
            except (release.Ended,*BAD_SCHEMA):
                where,cause=last if last and last[1]!="OK" else invalid[0] if invalid else (last[0] if last else "unknown",status)
                counts[(arm,where,cause)]+=1
            else:raise AssertionError("first-pass failure did not replay")
    return {name:[[*k,n] for k,n in sorted(counter.items())] for name,counter in
            (("first_pass_endpoint_diagnosis",counts),("invalid_rank_visits",rank_formats),
             ("attempts_by_stage",stages),("http_and_finish_reason",delivery),("successful_receipt_model_and_stop",mode))}

if __name__=="__main__":
    result=main()
    if (ORIGINAL/"finished.json").exists():
        first.pin(first.HERE/"TRANSPORT_AUDIT.json",result)
    print(json.dumps(result,ensure_ascii=False))
