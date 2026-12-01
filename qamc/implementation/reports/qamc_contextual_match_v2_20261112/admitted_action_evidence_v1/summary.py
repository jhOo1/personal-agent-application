"""Pair checked behavioral observations with unchanged grading receipts. No dispatch."""
from collections import Counter, defaultdict
import json

from pathlib import Path
from runpy import run_path

audit = run_path(str(Path(__file__).with_name("audit.py")))
ARMS, PRIVATE, READ, ROOT, WIDE, WIDE_PRIVATE, prepare = (audit[k] for k in (
    "ARMS", "PRIVATE", "READ", "ROOT", "WIDE", "WIDE_PRIVATE", "prepare"))
from wide_summary import metrics, rpe_cells


def score_cells(cards, rows, track):
    cells=rpe_cells(cards, rows, track)
    for c in cards:
        uid=c["uid"]
        raw = rows[uid,"G_FIGURE"].get("scores",{}).get(track)
        value=metrics.RPE_METRICS["score"]({"positions":c["positions"],"arms":{"F":{"scores":{track:raw}}}},"F",track)
        cells[uid,"G_FIGURE"]=None if value is None else dict(primary=value["matched"],positions=c["positions"],
                                                              full_match=int(value["exact"]),**value["metrics"])
    return cells


def main():
    pin=READ(PRIVATE/"FROZEN.json")
    if prepare()!=pin:
        raise ValueError("Source or answer provenance changed")
    settled=READ(PRIVATE/"SETTLED.json")
    cards=pin["cards"]
    extraction=settled["conditions"]
    reviews=settled["behavior"]
    if set(extraction)!=set(cards) or set(reviews)!={u for u,r in extraction.items() if r.get("value")}:
        raise ValueError("Incomplete audit ledger")
    wide=READ(WIDE_PRIVATE/"FROZEN.json")
    roster=[wide["cards"][u] for u in cards]
    rows={}
    for wave in wide["waves"]:
        if wave.startswith("development"):
            for study in (WIDE,ROOT/"wide_routed_figure_writer_v1"):
                for r in READ(study/wave/"private/SETTLED.json")["rows"]:
                    if r["uid"] in cards:
                        rows[r["uid"],r["method"]]=r
    coverage=Counter()
    arms={a:Counter() for a in ARMS}
    by_source=defaultdict(set)
    inspection={}
    for uid,c in cards.items():
        item=extraction[uid].get("value")
        if not item:
            coverage["no_condition" if extraction[uid]["status"]=="OK" else extraction[uid]["status"]]+=1
            continue
        rec=reviews[uid]
        if rec["status"]!="OK":
            coverage["review_"+rec["status"]]+=1
            continue
        ans=rec["value"]
        coverage[ans["applicability"]]+=1
        if ans["applicability"]!="APPLIES":
            continue
        visible=item["source_id"] in c["visible"]
        coverage["applies_visible" if visible else "applies_missing"]+=1
        labels={}
        for a,slot in c["slots"].items():
            status=ans["judgments"][slot]["status"] if slot else "MISSING_ANSWER"
            labels[a]=status
            arms[a][status]+=1
            by_source[a,status].add(c["group"])
        inspection[uid]={"group":c["group"],"source":item["source_id"],"visible":visible,"labels":labels}
    aggregate={}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells=score_cells(roster,rows,track)
        aggregate[track]={"entire_branch":metrics.common(roster,cells,ARMS),"judged_repairs":{}}
        for a in ARMS[1:]:
            for label,left,right in [("repair","VIOLATES","SATISFIES"),("regression","SATISFIES","VIOLATES")]:
                uu=[u for u,v in inspection.items() if v["visible"] and
                    (v["labels"]["G_SHORT"],v["labels"][a])==(left,right)]
                scope=[wide["cards"][u] for u in uu]
                aggregate[track]["judged_repairs"][a+"/"+label]={
                    "count":len(uu),"groups":len({c["group"] for c in scope}),
                    "paired_grades":metrics.common(scope,cells,("G_SHORT",a))}
        for u,c in inspection.items():
            c[track]={a:cells[u,a] for a in ARMS}
    ledger=settled["ledger"]
    print(json.dumps({"routes":pin["routes"], "actual_endpoint_availability":{a:sum(c["slots"][a] is not None
                     for c in cards.values()) for a in ARMS},"extraction_and_review":coverage,"arm_observations":arms,
                      "roots":{a:{s:len(groups) for (arm,s),groups in by_source.items() if arm==a} for a in ARMS},
                      "diagnostic_vs_grade":aggregate, "inspection":inspection, "requests":Counter(r["status"] for r in ledger),
                      "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                      "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in ledger)},indent=2))


if __name__=="__main__":
    main()
