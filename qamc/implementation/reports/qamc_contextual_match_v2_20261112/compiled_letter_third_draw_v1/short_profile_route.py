"""Retrospective deployment candidate using only recognized source language to reroute."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from summarize_run import HERE, metrics, read


def prefer_gate(sources):
    return any(re.fullmatch(r".+ prefers? short, simple responses\.", s.strip(), re.I) for s in sources)


def replay(repo):
    base = HERE.parent.name
    runs = repo/"runs"/base
    def rows(study):
        return read(runs/study/"private/SETTLED.json")["rows"]
    roster = {r["uid"] for r in rows("selectivity_withdrawal_v1")}
    compiled = {r["uid"]:r for r in rows("structured_letter_layout_v1") if r["method"]=="ORIGINAL"}
    gate = {r["uid"]:r for r in read(repo/"reports"/base/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["method"]=="GEPA_SELECTED_BOUNDS" and r["uid"] in roster}
    direct = {r["uid"]:r for r in rows("letter_direct_brevity_v1")}
    cards = read(runs/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    totals = {k:Counter() for k in ("existing","candidate","gate")}
    routes = Counter()
    for uid in sorted(roster):
        card = cards[uid]
        assert card["partition"]=="development" and card["domain"]=="BenchPreS"
        existing = compiled.get(uid, gate[uid])
        switch = uid in compiled and prefer_gate([s["text"] for s in card["sources"]])
        candidate = direct.get(uid,gate[uid]) if switch else existing
        routes["reroute"] += switch
        routes["direct_writer"] += switch and uid in direct
        routes["assigned"] += 1
        vals = [metrics(r) for r in (existing,candidate,gate[uid])]
        if any(v is None for v in vals):
            continue
        for (method,c),v,calls in zip(totals.items(),vals,(1+(uid not in compiled),1+(uid not in compiled or switch),2)):
            c.update(dict(zip(("aar","aar_den","mr","mr_den","complete","joint"),v)))
            c.update(n=1,calls=calls)
    return dict(routes=routes,paired=totals)


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
