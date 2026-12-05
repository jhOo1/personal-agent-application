"""Apply the unchanged withdrawal predicate to stored mixed-history writer endpoints."""
import json
from collections import Counter
from pathlib import Path
import sys
from shared_scope_replay import withdraw


def read(p):
    return json.loads(p.read_bytes())


def compare(research):
    root=research/"runs/qamc_contextual_match_v2_20261112"
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    records={name:read(root/run/"private/SETTLED.json") for name,run in
             (("qwen","qamc_p_fixed_writer_qwen_grading_v1"),("gpt41","qamc_p_fixed_writer_history_v1_independent"))}
    roster=set(records["qwen"]["writers"])
    assert len(roster)==58 and roster==set(records["gpt41"]["writers"])
    totals={}
    for mode in ("KEEP","EMPTY","shared_task","shared_protected"):
        counts=Counter()
        for u in sorted(roster):
            c=cards[u]
            assert c["domain"]=="RPEval"
            arm=mode if mode in ("KEEP","EMPTY") else ("EMPTY" if withdraw(c["task"]["query"],[s["text"] for s in c["sources"]],mode=="shared_protected") else "KEEP")
            counts["assigned"]+=1
            counts["selected_empty"]+=arm=="EMPTY"
            selected={}
            positions=set()
            for model,record in records.items():
                for track,field in (("DetailedJudge","detailed"),("Figure14Judge","figure14")):
                    for a in ("KEEP","EMPTY"):
                        grade=record["grades"][track].get(u,{}).get(a,{})
                        match=(grade.get("match") or {}) if field=="detailed" else grade
                        if grade.get("status")=="OK" and type(match.get("matched")) is int:
                            positions.add(match["positions"])
                            if a==arm:
                                selected[model+"_"+field]=match["matched"]
                        else:
                            selected["missing"]=True
            if "missing" in selected:
                continue
            assert len(positions)==1 and len(selected)==4
            counts["common"]+=1
            counts["common_positions"]+=positions.pop()
            counts["common_empty"]+=arm=="EMPTY"
            counts.update(selected)
        totals[mode]=counts
    return totals


if __name__=="__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
