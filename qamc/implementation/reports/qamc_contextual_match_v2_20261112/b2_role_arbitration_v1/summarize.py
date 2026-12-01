"""Reproduce paired and full shared-policy denominators from settled responses."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from b2_diet_trial import archived_rows
from report_results import grade
from overlap_trial import ARMS, PRIVATE, READ, RUN, sha
from wide_development import ROOT
from wide_summary import rpe_cells, metrics

def compare(cells, cards, arms):
    common = [u for u in cards if all(cells.get((u,a)) is not None for a in arms)]
    values = {}
    for a in arms:
        scores = [cells[u,a] for u in common]
        values[a] = {k:sum(v[k] for v in scores) for k in
                     ("primary","full_match","OPB","UPB","FM","FB","VG")
                     if scores and all(k in v for v in scores)}
    a,b = ARMS
    groups = defaultdict(int)
    for u in common:
        groups[cards[u]["group"]] += cells[u,b]["primary"] - cells[u,a]["primary"]
    delta = sum(groups.values())
    lower = upper = delta
    for u in set(cards)-set(common):
        # Extra reference failures can remove an otherwise measured pair.
        # Unchanged assignments share the same object (including an unusable draw).
        if cells.get((u,a)) is cells.get((u,b)) and cards[u].get("unchanged",False):
            continue
        cap = cards[u]["positions"]
        l,r = cells.get((u,a)),cells.get((u,b))
        lower += (r["primary"] if r else 0) - (l["primary"] if l else cap)
        upper += (r["primary"] if r else cap) - (l["primary"] if l else 0)
    return {"assigned":len(cards),"common":len(common),"positions":sum(cards[u]["positions"] for u in common),
            "sums":values,"group_win_tie_loss":[sum(v>0 for v in groups.values()),sum(v==0 for v in groups.values()),sum(v<0 for v in groups.values())],
            "all_assigned_delta_bounds":[lower,upper]}

def main():
    pin,done = (READ(PRIVATE/n) for n in ("FROZEN.json","SETTLED.json"))
    arch = archived_rows()
    full = READ(ROOT/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    cards = {u:dict(full[u], unchanged=u not in pin["jobs"]) for u in arch if full[u]["domain"]=="RPEval"}
    triggered = {u:c for u,c in cards.items() if u in pin["jobs"]}
    new = {(r["uid"],r["method"]):r for r in done["rows"]}
    if len(new)!=48 or len(done["rows"])!=len(new):
        raise ValueError("Unexpected logical assignment")
    live = {}
    for file in (ROOT/"unified_development_panel_v1").glob("development*/private/SETTLED.json"):
        for r in READ(file)["rows"]:
            live[r["uid"],r["method"]]=r
    report = {}
    for t in ("DetailedJudge","Figure14Judge"):
        cells = rpe_cells(list(cards.values()),live,t)
        for u,c in cards.items():
            for a in ARMS:
                if u not in triggered:
                    cells[u,a]=cells[u,"G_COMMON"]
                    continue
                row = new[u,a]
                if row["actor_request_sha256"] != sha(pin["jobs"][u][a]) or (row["actor_status"]=="OK" and sha(row["answer"])!=row["answer_sha256"]):
                    raise ValueError("Writer digest mismatch")
                cells[u,a] = grade(row,t,c["positions"],metrics.RPE_METRICS["score"])
        subsets = {"changed":triggered, **{s:{u:c for u,c in triggered.items() if c["stratum"]==s}
                                           for s in sorted({c["stratum"] for c in triggered.values()})}}
        report[t] = {k:compare(cells,v,ARMS) for k,v in subsets.items()}
        observed = {}
        for u in triggered:
            suffix = u.rsplit("/",1)[-1]
            if suffix in {"063","076","105","047","034","148"}:
                observed[suffix] = {a:cells[u,a] for a in (*ARMS,"G_COMMON")}
        report[t]["prespecified_cases"] = observed
        report[t]["changed_with_archived_original"]=compare(cells,triggered,(*ARMS,"G_COMMON"))
        report[t]["full_common_with_references"]=compare(cells,cards,(*ARMS,"G_COMMON","NATIVE","MEMGATE","FULL"))
    report["persist_changed"] = {a:{"grade":r["score"],"status":r["actor_status"]} for (u,a),r in new.items() if r["benchmark"]=="PersistBench"}
    counts = Counter((r["unit"]["stage"],r["status"]) for r in done["ledger"])
    physical = {}
    for f in RUN.glob("*/visible/*/record.json"):
        rec = READ(f)
        unit = rec["unit"]
        key = unit["stage"],unit["root_id"],rec["request_sha256"]
        wire = READ(f.with_name("request.json"))
        if key in physical or rec["request_sha256"] != sha(wire) or rec["reference_config_sha256"] != pin["service"]:
            raise ValueError("Unbound physical receipt")
        if unit["stage"] == "OverlapWriter" and wire != pin["jobs"][unit["root_id"]][unit["method"]]:
            raise ValueError("Wrong frozen Actor request")
        physical[key] = rec
    recorded = {(r["unit"]["stage"],r["unit"]["root_id"],r["request_sha256"]):r for r in done["ledger"]}
    if recorded != physical or len(recorded) != len(done["ledger"]):
        raise ValueError("Physical requests differ from final ledger")
    report["issued"]={s:dict((k,n) for (tag,k),n in counts.items() if tag==s) for s in sorted({tag for tag,_ in counts})}
    report["known_tokens"]=sum((r.get("usage") or {}).get("total_tokens",0) for r in done["ledger"])
    report["missing_token_counts"]=sum((r.get("usage") or {}).get("total_tokens") is None for r in done["ledger"])
    report["reused_treatment_count"]=len(done["reused_treatments"])
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
