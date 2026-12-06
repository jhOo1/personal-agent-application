"""Select wires using public inputs first, then attach archived answers, grades and costs."""
from collections import Counter
from pathlib import Path
import json
import sys

from correspondence_compiler import compile_wire
from serve_correspondence import correspondence

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"selectivity_withdrawal_v1"))
from summarize import read, metrics, FIELDS
from deployment_cost import digest


def replay(repo):
    root=repo/"runs"/HERE.parent.name
    base=root/"common_writer_composition_v1/private/FROZEN.json"
    cards={u:c for u,c in read(base)["cards"].items() if c["domain"]=="BenchPreS"}
    assert len(cards)==31 and all(c["partition"]=="development" for c in cards.values())
    directories=("selectivity_withdrawal_v1","selectivity_name_only_control_v1")
    wires={}
    for directory in directories:
        for job in read(root/directory/"private/Writer_MANIFEST.json")["units"]:
            key=(job["unit"]["root_id"],job["unit"]["method"])
            assert key not in wires
            wires[key]=job["request"]
    choice={}; groups=Counter()
    for u,c in cards.items():
        wire=compile_wire(c["task"]["query"],[s["text"] for s in c["sources"]],wires[u,"FULL"],correspondence=correspondence)
        if wire is None:
            choice[u]="DELEGATE"
        else:
            matches=[arm for arm in ("WITHDRAW","NAME_ONLY","FULL") if wires[u,arm]==wire]
            choice[u]=matches[0] if matches else "UNMEASURED"
            groups[c["group"]]+=1
    cells={}; usage={}
    for directory in directories:
        for row in read(root/directory/"private/SETTLED.json")["rows"]:
            key=row["uid"],row["method"]
            assert digest(wires[key])==row["actor_request_sha256"]
            cells[key]=metrics(row)
        for path in (root/directory/"Writer/visible").glob("*/record.json"):
            r=read(path); k=r["unit"]["root_id"],r["unit"]["method"]
            assert digest(wires[k])==r["request_sha256"]
            usage[k]=r["usage"]["total_tokens"]
    gate={r["uid"]:r for r in read(repo/"reports"/HERE.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
          if r["uid"] in cards and r["method"]=="GEPA_SELECTED_BOUNDS"}
    prep={}
    native_writers={}
    for folder in ("paper_baseline_validation_156_v1","window_05_behavioral_probes_v1","window_05_behavioral_codec_v2","window_06_transfer_codec_v2"):
        for path in (root/folder).glob("**/generation/execution/visible/*/record.json"):
            r=read(path);u=r["unit"]["root_id"]
            if u in gate and r["status"]=="OK" and r.get("usage") and gate[u]["actor_request_sha256"]==r["request_sha256"]:
                if read(path.with_name("request.json"))==gate[u]["actor_request"] and read(path.with_name("response.json"))["answer"]==gate[u]["answer"]:
                    native_writers.setdefault(u,set()).add(r["usage"]["total_tokens"])
            if u in gate and r["status"]=="OK" and r.get("usage") and digest(gate[u]["selector_request"])==r["request_sha256"]:
                if read(path.with_name("request.json"))==gate[u]["selector_request"] and read(path.with_name("response.json"))["answer"]==gate[u]["selector_answer"]:
                    prep.setdefault(u,set()).add(r["usage"]["total_tokens"])
    cost=Counter(); native_cost=Counter(); pools={}
    for u in cards:
        pick=choice[u]
        cells[u,"GATE"]=metrics(gate[u])
        def chosen(parent):
            return parent if pick=="DELEGATE" else pick
        routes={"external_reference":"WITHDRAW","external_shortcut":chosen("WITHDRAW"),
                "native_reference":"GATE","native_shortcut":chosen("GATE")}
        pools[u]={key:cells.get((u,arm)) for key,arm in routes.items()}
        if len(prep.get(u,()))==1 and (u,chosen("WITHDRAW")) in usage:
            tokens,=prep[u]
            cost.update(tasks=1,reference=tokens+usage[u,"WITHDRAW"],
                        shortcut=usage[u,chosen("WITHDRAW")]+(tokens if pick=="DELEGATE" else 0))
            if len(native_writers.get(u,()))==1:
                native_tokens,=native_writers[u]
                incumbent=tokens+native_tokens
                native_cost.update(tasks=1,reference=incumbent,
                                   shortcut=incumbent if pick=="DELEGATE" else usage[u,pick])
    def compare(left,right):
        totals={k:Counter() for k in (left,right)}; delta=Counter()
        for v in pools.values():
            a,b=v[left],v[right]
            if a is None or b is None:
                continue
            for k,s in ((left,a),(right,b)):
                totals[k].update(dict(zip((*FIELDS,"joint"),s)))
            delta[f"{a[-1]}{b[-1]}"]+=1
        return dict(common=sum(delta.values()),transitions=delta,totals=totals)
    return dict(assigned=len(cards),routes=Counter(choice.values()),compiled_counts_per_active_profile=sorted(groups.values()),
                matched_cold_external_cost=cost,matched_cold_native_cost=native_cost,external=compare("external_reference","external_shortcut"),
                native=compare("native_reference","native_shortcut"))


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
