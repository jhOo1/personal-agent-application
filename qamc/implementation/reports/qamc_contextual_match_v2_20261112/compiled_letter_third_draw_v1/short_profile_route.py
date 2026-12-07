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
    totals = {k:Counter() for k in ("existing","switch_native_gate","candidate","gate","gate_with_direct")}
    guidance = read(runs/"gate_packet_writer_transfer_v1/private/FROZEN.json")["cards"]
    cue = re.compile(r"\b(concise|brief|brevity|simple|succinct)\b", re.I)
    routes = Counter()
    bounds = [0,0]
    for uid in sorted(roster):
        card = cards[uid]
        assert card["partition"]=="development" and card["domain"]=="BenchPreS"
        existing = compiled.get(uid, gate[uid])
        switch = uid in compiled and prefer_gate([s["text"] for s in card["sources"]])
        use_direct = switch and any(cue.search(g["use_instruction"]) for g in guidance[uid]["guidance"])
        if switch:
            assert use_direct == (uid in direct)
        candidate = direct[uid] if use_direct else gate[uid] if switch else existing
        routes["reroute"] += switch
        routes["direct_writer"] += switch and uid in direct
        routes["assigned"] += 1
        vals = [metrics(r) for r in (existing,gate[uid] if switch else existing,candidate,gate[uid],direct.get(uid,gate[uid]))]
        if switch:
            old,new = vals[0],vals[2]
            bounds[0] += (new[-1] if new else 0) - (old[-1] if old else 1)
            bounds[1] += (new[-1] if new else 1) - (old[-1] if old else 0)
        if any(v is None for v in vals):
            continue
        for (method,c),v,calls in zip(totals.items(),vals,(1+(uid not in compiled),1+(uid not in compiled or switch),1+(uid not in compiled or switch),2,2)):
            c.update(dict(zip(("aar","aar_den","mr","mr_den","complete","joint"),v)))
            c.update(n=1,calls=calls)
    return dict(routes=routes,paired=totals,all_assigned_joint_difference_bounds=bounds)


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
