"""Summarize all allocated writer and grading outcomes without exporting source text."""
from collections import Counter
import json
from pathlib import Path
import sys


def summarize(root):
    def read(p):
        return json.loads(p.read_bytes())
    data = read(root/"writer_by_visible_role_transfer_v1/private/SETTLED.json")
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    old = read(root/"feasible_fallback_writer_v1/private/SETTLED.json")["writers"]
    groups = {cards[u]["group"] for u in data["writers"]}
    assert groups.isdisjoint({cards[u]["group"] for u in old}) and len(data["writers"]) == 3
    methods = ("GENERAL","FEASIBLE","CONSTRUCT")
    tracks = ("DetailedJudge","Figure14Judge")
    baseline = read(Path(__file__).resolve().parent.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
    families, histories, ids = {}, {}, []
    for uid,c in sorted(cards.items()):
        if c["domain"] == "RPEval":
            f = json.dumps(c["task"],sort_keys=True)
            h = json.dumps([c["task"],c["sources"]],sort_keys=True)
            ids.append((uid,families.setdefault(f,len(families)+1),histories.setdefault(h,len(histories)+1)))
    baseline_by_uid = {}
    by_key = {}
    for row in baseline:
        key = (row["task"],row["task_history"])
        assert by_key.setdefault(key,row) == row
    assert {(f,h) for _,f,h in ids} == set(by_key)
    for uid,f,h in ids:
        row = by_key[f,h]
        assert (f,h) == (row["task"],row["task_history"]) and row["positions"] == len(cards[uid]["sources"])
        baseline_by_uid[uid] = row["scores"]["old"]
    old_groups = {cards[u]["group"] for u in old}
    outside = {u for u,_,_ in ids if cards[u]["group"] not in old_groups}
    assert len(outside) == 28
    rows, totals, statuses = [], {t:Counter() for t in tracks}, Counter()
    for u, outcomes in data["writers"].items():
        n = len(cards[u]["sources"])
        row = {"positions": n, "deployed": baseline_by_uid[u]}
        for t in tracks:
            row[t] = []
            for m in methods:
                g = data["grades"][t].get(u, {}).get(m,{})
                statuses[t+"/"+g.get("status","missing")] += 1
                v = g.get("match",g)
                row[t].append(v["matched"] if g.get("status") == "OK" else None)
                if g.get("status") == "OK":
                    assert v["positions"] == n
        if all(None not in row[t] for t in tracks):
            for t in tracks:
                totals[t].update(dict(zip(methods,row[t])))
                totals[t]["positions"] += n
        rows.append(row)
    bounds = {}
    for t in tracks:
        bounds[t] = {}
        for j, method in enumerate(methods[1:],start=1):
            differences = []
            for row in rows:
                x,y = row[t][j], row[t][0]
                n = row["positions"]
                differences.append(((0 if x is None else x)-(n if y is None else y),
                                    (n if x is None else x)-(0 if y is None else y)))
            bounds[t][method] = [sum(pair[i] for pair in differences) for i in (0,1)]
    allocation = {}
    for i,t in enumerate(tracks):
        sums = Counter()
        for u in outside:
            original = baseline_by_uid[u][i]
            if u in data["writers"]:
                observed = [data["grades"][t].get(u,{}).get(m,{}) for m in methods]
                if any(g.get("status") != "OK" for g in observed):
                    continue
                vals = [g.get("match",g)["matched"] for g in observed]
            else:
                vals = [original]*len(methods)
            if original is None:
                continue
            sums["positions"] += len(cards[u]["sources"])
            sums["tasks"] += 1
            sums["deployed"] += original
            sums.update(dict(zip(methods,vals)))
        allocation[t] = sums
    return dict(all_assigned_difference_vs_general=bounds, new_group_panel=allocation, distinct_queries=len({cards[u]["task"]["query"] for u in data["writers"]}),method_order=methods,distinct_groups=len(groups),rows=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),complete_totals=totals,grade_statuses=statuses,requests=len(data["usage"]),usage_missing=sum(not e.get("usage") for e in data["usage"]),reported_tokens=sum((e.get("usage") or {}).get("total_tokens",0) for e in data["usage"]))


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),sort_keys=True,indent=2))
