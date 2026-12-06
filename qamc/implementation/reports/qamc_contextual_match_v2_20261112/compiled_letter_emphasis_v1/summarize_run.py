from collections import Counter
import json
from pathlib import Path
import sys

from span_guard import reject_truncated_title
from trial import BASE,HERE,read,inputs,compile_wire,correspondence
sys.path.insert(0,str(HERE.parent/"selectivity_withdrawal_v1"))
from summarize import metrics,FIELDS


def compare(cells, ids, arms):
    totals={a:Counter() for a in arms}
    common=[u for u in ids if all(cells[u,a] is not None for a in arms)]
    bounds={}
    for arm in arms:
        available=[cells[u,arm] for u in ids if cells[u,arm] is not None]
        successes=sum(v[-1] for v in available)
        bounds[arm]=[successes,successes+len(ids)-len(available)]
        for u in common:
            totals[arm].update(dict(zip((*FIELDS,"joint"),cells[u,arm])))
    transitions=Counter("".join(str(cells[u,a][-1]) for a in arms) for u in common)
    return dict(assigned=len(ids),common=len(common),totals=totals,joint_bounds=bounds,transitions=transitions)


def summarize(repo):
    root=repo/"runs"/BASE
    wide=read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    dev={u:c for u,c in wide.items() if c["domain"]=="BenchPreS" and c["partition"]=="development"}
    external=root/"selectivity_withdrawal_v1/private"
    full={v["unit"]["root_id"]:v["request"] for v in read(external/"Writer_MANIFEST.json")["units"] if v["unit"]["method"]=="FULL"}
    answers={r["uid"]:r for r in read(external/"SETTLED.json")["rows"] if r["method"]=="WITHDRAW"}
    native={r["uid"]:r for r in read(repo/"reports"/BASE/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["uid"] in dev and r["method"]=="GEPA_SELECTED_BOUNDS"}
    plan,extra,compiled=inputs(repo)
    fresh={r["uid"]:r for r in read(root/"correspondence_selector_shortcut_v1_extra/private/SETTLED.json")["rows"]}
    for i in range(len(plan["waves"])):
        for r in read(root/"benchpres_repeat_matched_v1"/f"wave-{i}/RESULTS.json"):
            if r["uid"] in extra and r["method"]=="GEPA_SELECTED_BOUNDS" and r["replicate"]==0:
                native[r["uid"]]=r
    result=read(root/HERE.name/"private/SETTLED.json")
    changed={r["uid"]:r for r in result["rows"]}
    cells={}
    for u in (*dev,*extra):
        if u in dev:
            c=dev[u];wire=compile_wire(c["task"]["query"],[s["text"] for s in c["sources"]],full[u],correspondence=correspondence)
            old=answers[u] if wire is not None else native[u]
        else:
            old=fresh[u] if compiled[u][0] is not None else native[u]
        cells[u,"native"]=metrics(native[u])
        cells[u,"hybrid"]=metrics(old)
        cells[u,"render"]=metrics(changed.get(u,old))
        reject = u in changed and reject_truncated_title(changed[u]["answer"])
        cells[u,"title_guard"]=cells[u,"hybrid"] if reject else cells[u,"render"]
    return dict(changed=Counter(r["panel"] for r in changed.values()),
                development=compare(cells,dev,("native","hybrid","render")),
                extra=compare(cells,extra,("hybrid","render")),
                extra_native=compare(cells,extra,("native","render")),
                posthoc_title_guard_development=compare(cells,dev,("hybrid","render","title_guard")),
                posthoc_title_guard_extra=compare(cells,extra,("hybrid","render","title_guard")),
                rejected_titles=sum(reject_truncated_title(r["answer"]) for r in changed.values()),
                changed_only=compare(cells,changed,("hybrid","render")),
                statuses=Counter(r["status"] for r in result["ledger"]),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in result["ledger"]),
                unknown_usage=sum(not r.get("usage") for r in result["ledger"]),stats=result["stats"])


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1]).resolve()),indent=2))
