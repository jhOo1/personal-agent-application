"""Select exact archived branches using IPE rankings before joining grades."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from wide_development import ARMS, PRIVATE, READ, ROOT, RUN as WIDE, sha
from wide_summary import rpe_cells, paired_source_robustness
import summarize_extension as metrics

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
FOLLOW={f"development-{i:02}" for i in range(9,13)}
history_on=run_path(str(HERE.parent/"ipe_lazy_execution_v1/policy.py"))["history_on"]


def choose(orders):
    return "G_SHORT" if history_on(orders) else "NATIVE"


def freeze():
    parent=READ(PRIVATE/"FROZEN.json")
    uids={u for u,c in parent["cards"].items() if c["domain"]=="RPEval" and c["partition"]=="development"}
    native=READ(ROOT/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    formal=READ(HERE.parent/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
    selected, origin = {}, {}
    for row in formal:
        u=row["uid"]
        if u not in uids or row["method"]!="RPR_PAPER_FULL":
            continue
        ranking=row["aggregation"]
        ids=[x["memory_id"] for x in parent["cards"][u]["sources"]]
        if u in selected or [a["memory_id"] for a in ranking]!=ids:
            raise ValueError("Candidate order changed")
        orders=[a["ipe_order"] for a in ranking]
        origin[u]="archived_order"
        if row.get("reader_requests"):
            if row["reader_requests"]["RPR_IPE"]["model"]!="qwen3.8-flash" or row["reader_statuses"]["RPR_IPE"]!="OK":
                raise ValueError("Unverified estimator wire")
            origin[u]="archived_order_with_reader_wire"
        arm=choose(orders)
        if (arm=="G_SHORT")!=native[u]["history_open"]:
            raise ValueError("Recovered IPE decision differs from specialist route")
        selected[u]=arm
    if set(selected)!=uids or len(uids)!=151:
        raise ValueError("Unexpected development assignment")
    return {"selected":selected,"origin":origin,"parent":sha(parent),
            "contract":sha((HERE/"PROTOCOL.md").read_bytes()),"code":sha((HERE/"replay.py").read_bytes())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","read"))
    args=p.parse_args()
    pin=freeze()
    out=RUN/"private/FROZEN.json"
    if args.action=="freeze":
        from wide_development import ext
        out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        ext.PROBE.freeze(out,pin)
        print(sha(pin))
        return
    if READ(out)!=pin:
        raise ValueError("Branch mapping changed")
    parent=READ(PRIVATE/"FROZEN.json")
    cards,rows,future=[],{},set()
    for w,ids in parent["waves"].items():
        settled=WIDE/w/"private/SETTLED.json"
        if not w.startswith("development") or not settled.exists():
            continue
        us=set(ids)&pin["selected"].keys()
        cards.extend(parent["cards"][u] for u in sorted(us))
        if w in FOLLOW:
            future.update(us)
        rows.update({(r["uid"],r["method"]):r for r in READ(settled)["rows"] if r["uid"] in us})
    caps={c["uid"]:c["positions"] for c in cards}
    scopes={"all":cards,"discovery":[c for c in cards if c["uid"] not in future],
            "follow_up":[c for c in cards if c["uid"] in future]}
    for group in ("all_A","B_only","contains_C"):
        scopes[group]=[c for c in cards if c["stratum"]==group]
    results={}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells=rpe_cells(cards,rows,track)
        for c in cards:
            u=c["uid"]
            branch=pin["selected"][u]
            cells[u,"HYBRID"]=cells[u,branch]
            cells[u,"REVERSE"]=cells[u,"G_SHORT" if branch=="NATIVE" else "NATIVE"]
        for name,subset in scopes.items():
            if subset:
                results[track+"/"+name]={"common":metrics.common(subset,cells,("HYBRID","G_SHORT","NATIVE","REVERSE")),
                    "pair":{a:metrics.compare(subset,cells,caps,"HYBRID",a) for a in ("G_SHORT",*metrics.RPE_BASES)},
                    "by_source":paired_source_robustness(subset,cells,"HYBRID","NATIVE")}
    print(json.dumps({"assigned":len(cards),"next_wave_tasks":len(future),"branches":Counter(pin["selected"].values()),
          "provenance":Counter(pin["origin"].values()),"results":results},indent=2))


if __name__=="__main__":
    main()
