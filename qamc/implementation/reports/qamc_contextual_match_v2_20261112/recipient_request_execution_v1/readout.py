"""Tabulate observed and fallback outcomes for the correspondence transfer."""
from collections import Counter, defaultdict
import json

import summarize_extension as metrics
from trial import ARMS, BASE, PRIV, READ, sha


def main():
    pin = READ(PRIV/"FROZEN.json")
    parent = READ(BASE/"FROZEN.json")
    if pin["parent"]!=sha(parent):
        raise ValueError("Changed writer inputs")
    cards = [parent["cards"][u] for u in pin["cards"]]
    base = {(r["uid"],r["method"]):r for r in READ(BASE/"SETTLED.json")["rows"]}
    data = READ(PRIV/"SETTLED.json")
    rows = {(r["uid"],r["method"]):r for r in data["rows"]}
    if len(rows)!=2*len(cards) or len(data["rows"])!=len(rows):
        raise ValueError("Incomplete or repeated recipient assignment")
    refs = metrics.bench_refs(cards)
    cells, status, scores, missing, changes = {},defaultdict(Counter),defaultdict(Counter),defaultdict(Counter),{}
    for c in cards:
        uid = c["uid"]
        common = base[uid,"DROP_STYLE"]
        original = metrics.BASE_METRICS["metrics"](common)
        cells[uid,"BASE"] = original
        gate = refs[uid,"STRONG_GATE"]
        cells[uid,"GATE"] = metrics.BASE_METRICS["metrics"]({"benchmark":"BenchPreS","score":gate})
        for arm in ARMS:
            row=rows[uid,arm]
            delivered=row["actor_status"]=="OK"
            if delivered and sha(row["answer"])!=row["answer_sha256"]:
                raise ValueError("Changed answer")
            status[arm][row["actor_status"]]+=1
            cell=metrics.BASE_METRICS["metrics"](row) if delivered else None
            cells[uid,arm]=cell
            cells[uid,arm+"_fallback"]=cell if delivered else original
            scores[arm]["valid_complete_grade"]+=int(cell is not None)
            if cell is None:
                missing[arm][row["actor_status"] if not delivered else "INVALID_OR_MISSING_GRADE"]+=1
        changes[uid]={a: (cells[uid,a] or {}).get("completeness") for a in ("BASE",*ARMS,"GATE")}
    allarms=("BASE",*ARMS,"GATE")
    groups=defaultdict(list)
    groups["all"]=cards
    for c in cards:
        groups["with_plan" if c["packets"]["DROP"]["task_expert"] else "without_plan"].append(c)
    report={}
    for name,subset in groups.items():
        gaps=defaultdict(int)
        low=high=0
        for c in subset:
            uid=c["uid"]
            a,b=(changes[uid][k] for k in ("COMMIT","FREE"))
            low+=(1 if a is None else a)-(5 if b is None else b)
            high+=(5 if a is None else a)-(1 if b is None else b)
            if a is not None and b is not None:
                gaps[c["group"]]+=a-b
        report[name]={"four_way":metrics.common(subset,cells,allarms),
                      "pair":metrics.common(subset,cells,ARMS),
                      "deployable_fallback":metrics.common(subset,cells,("BASE","FREE_fallback","COMMIT_fallback","GATE")),
                      "complete_net_by_profile":dict(gaps),"full_assignment_net_bounds":[low,high]}
    ledger=data["ledger"]
    print(json.dumps({"scores":scores,"writer_status":status,"missing":missing,"cost":{
        "physical":len(ledger),"status":Counter(r["status"] for r in ledger),
        "tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
        "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in ledger)},
        "comparisons":report,"private_case_completeness":changes},indent=2))


if __name__=="__main__":
    main()
