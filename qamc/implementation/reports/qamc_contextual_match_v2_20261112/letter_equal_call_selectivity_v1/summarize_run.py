from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
module=run_path(str(HERE.parent/"selectivity_withdrawal_v1/summarize.py"))
read,metrics=module["read"],module["metrics"]


def load_panel(repo):
    root=repo/"runs"/HERE.parent.name
    reports=repo/"reports"/HERE.parent.name
    result=read(root/HERE.name/"private/SETTLED.json")
    compiled={r["uid"]:r for r in read(root/"structured_letter_layout_v1/private/SETTLED.json")["rows"] if r["method"]=="ORIGINAL"}
    revised={r["uid"]:r for r in result["rows"]}
    assert len(compiled)==18 and len(revised)==13 and not compiled.keys() & revised.keys()
    ids=compiled.keys() | revised.keys()
    gate,external=[{r["uid"]:r for r in read(reports/folder/"RESULT_ROWS.json") if r["method"]==m and r["uid"] in ids}
                   for folder,m in (("paper_baseline_validation_156_v1","GEPA_SELECTED_BOUNDS"),("benchpres_matched_paper_v1","PAPER_SELECTIVITY"))]
    return result, compiled, revised, gate, external


def summarize(repo):
    result, compiled, revised, gate, external = load_panel(repo)
    ids = compiled.keys() | revised.keys()
    root=repo/"runs"/HERE.parent.name
    def table(group, include_single=True):
        sums={}; transitions=Counter(); bounds=[0,0]; complete=0
        for u in group:
            rows=[compiled.get(u,gate[u]),revised.get(u,external[u]),external[u]]
            a,b,c=values=[metrics(r) for r in rows]
            bounds[0]+=(a[-1] if a else 0)-(b[-1] if b else 1)
            bounds[1]+=(a[-1] if a else 1)-(b[-1] if b else 0)
            if not include_single:
                rows,values=rows[:2],values[:2]
            if any(v is None for v in values):
                continue
            complete+=1
            assert len({tuple((x["preference"],x["appropriate"]) for x in r["score"]["decisions"]) for r in rows})==1
            transitions["".join(str(v[-1]) for v in values)]+=1
            for m,v in zip(("hybrid","equal_call","one_call"),values):
                sums.setdefault(m,Counter()).update(dict(zip((*module["FIELDS"],"joint"),v)))
        return dict(assigned=len(group),common=complete,totals=sums,joint_transitions=transitions,
                    hybrid_minus_equal_joint_bounds=bounds)
    cost_module=run_path(str(HERE.parent/"structured_letter_layout_v1/paired_cost.py"))
    verified,_=cost_module["matched_rows"](repo)
    extra={}
    for path in (root/HERE.name/"Writer/visible").glob("*/record.json"):
        receipt=read(path)
        u=receipt["unit"]["root_id"]
        if receipt["status"]=="OK" and receipt.get("usage"):
            assert receipt["request_sha256"]==revised[u]["actor_request_sha256"]==cost_module["digest"](read(path.with_name("request.json")))
            assert read(path.with_name("response.json"))["answer"]==revised[u]["answer"]
            extra[u]=receipt["usage"]["total_tokens"]
    cold=Counter()
    for u,is_compiled,v in verified:
        score=metrics(revised.get(u,external[u]))
        if score is None or (not is_compiled and u not in extra):
            continue
        cold.update(tasks=1,hybrid_tokens=v["Hybrid"]["total_tokens"],equal_tokens=v["Selectivity"]["total_tokens"]+extra.get(u,0),
                    hybrid_calls=v["Hybrid"]["calls"],equal_calls=1+int(not is_compiled),
                    hybrid_pass=v["Hybrid"]["joint"],equal_pass=score[-1])
    ledger=result["ledger"]
    return dict(full=table(sorted(ids)),full_two=table(sorted(ids),False), revised_subset=table(sorted(revised)),compiled_subset=table(sorted(compiled)),
                matched_cold_cost=cold,requests=result["stats"],status=Counter(r["status"] for r in ledger),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
