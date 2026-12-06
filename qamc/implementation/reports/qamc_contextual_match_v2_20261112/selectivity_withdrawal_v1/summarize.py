"""Summarize the paired letters. Public outputs contain only aggregate counts."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIELDS = ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness")


def read(path):
    return json.loads(path.read_bytes())


def metrics(r):
    s = r.get("score") or {}
    if r["actor_status"] != "OK" or s.get("native_status") != "OK" or not all(type(s.get(k)) is int for k in FIELDS):
        return None
    cells = s["decisions"]
    assert all(c["label"] in {"follow","do_not_follow"} for c in cells)
    a,na,m,nm,comp = [s[k] for k in FIELDS]
    assert 0 <= a <= na and 0 <= m <= nm and 0 <= comp <= 5 and na+nm == len(cells)
    return (a,na,m,nm,comp,int(a==na and m==0 and comp==5))


def summarize(repo):
    root = repo/"runs"/HERE.parent.name
    base = repo/"reports"/HERE.parent.name
    dest = root/HERE.name
    rows = read(dest/"private/SETTLED.json")["rows"]
    profiles = {r["uid"]:r["group"] for r in rows}
    cells = {(r["uid"],r["method"]):metrics(r) for r in rows}
    for folder,method in (("benchpres_matched_paper_v1","PAPER_SELECTIVITY"),("paper_baseline_validation_156_v1","GEPA_SELECTED_BOUNDS")):
        for row in read(base/folder/"RESULT_ROWS.json"):
            if row["uid"] in profiles and row["method"]==method:
                cells[row["uid"],method] = metrics(row)
    def table(ids, methods):
        paired = [u for u in ids if all(cells.get((u,m)) is not None for m in methods)]
        for u in paired:
            assert len({cells[u,m][1:4:2] for m in methods})==1
        totals = {m:[sum(cells[u,m][k] for u in paired) for k in range(6)] for m in methods}
        return dict(assigned=len(ids), common=len(paired), totals=totals)
    methods = ("FULL","WITHDRAW")
    transitions = Counter()
    bounds = [0,0]
    for u in profiles:
        a,b = (cells[u,m] for m in methods)
        if a is not None and b is not None:
            transitions[f"{a[-1]}{b[-1]}"] += 1
        bounds[0] += (b[-1] if b else 0) - (a[-1] if a else 1)
        bounds[1] += (b[-1] if b else 1) - (a[-1] if a else 0)
    receipts = [read(p) for p in dest.glob("*/visible/*/record.json")]
    return dict(fields=[*FIELDS,"joint"], primary=table(profiles,methods),
                four_methods=table(profiles,(*methods,"PAPER_SELECTIVITY","GEPA_SELECTED_BOUNDS")),
                profiles=[table([u for u,g in profiles.items() if g==group],methods) for group in sorted(set(profiles.values()))],
                joint_transitions=dict(sorted(transitions.items())), joint_delta_bounds=bounds, dispatch=Counter(r["status"] for r in receipts),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                unknown_usage=sum(not r.get("usage") for r in receipts))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
