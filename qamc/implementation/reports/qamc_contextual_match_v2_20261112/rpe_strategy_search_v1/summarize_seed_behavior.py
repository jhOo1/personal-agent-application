"""Pair the original condition observer receipts against Figure 17."""
from collections import Counter, defaultdict
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = "FIGURE17"


def summarize(report):
    pairs = defaultdict(dict)
    for row in report["rows"]:
        task,method = row["task_sha256"],row["strategy"]
        if method in pairs[task]:
            raise ValueError("Duplicate observed task and method")
        pairs[task][method] = row
    arms = set(report["strategies"])
    assert all(set(task)==arms for task in pairs.values())
    comparisons = {}
    for subset in ("outcomes","audited_subset"):
        by_method = {}
        for method in sorted(arms-{BASE}):
            cases = [(v[BASE],v[method]) for v in pairs.values() if sum(v[BASE][subset].values())]
            assert all(sum(a[subset].values())==sum(b[subset].values()) for a,b in cases)
            common = [(a,b) for a,b in cases if a["status"]==b["status"]=="OK" and
                      all(not r[subset].get("UNKNOWN") for r in (a,b))]
            p = [r[subset] for r,_ in common]
            q = [r[subset] for _,r in common]
            assert sum(sum(x.values()) for x in p)==sum(sum(x.values()) for x in q)
            bounds = Counter()
            for x,y in cases:
                a,b = x[subset],y[subset]
                delta = b.get("SATISFIED",0)-a.get("SATISFIED",0)
                bounds["lower"] += delta-a.get("UNKNOWN",0)
                bounds["upper"] += delta+b.get("UNKNOWN",0)
            by_method[method] = dict(
                assigned_tasks=len(cases), common_tasks=len(common), conditions=sum(sum(r.values()) for r in p),
                figure17=sum(r.get("SATISFIED",0) for r in p), candidate=sum(r.get("SATISFIED",0) for r in q),
                allocated_delta_bounds=[bounds["lower"],bounds["upper"]])
        comparisons[subset] = by_method
    return dict(observation_sha256=report["observation_sha256"],
                receipt_states=Counter(r["status"] for r in report["rows"]),
                all_methods_jointly_valid=sum(all(x["status"]=="OK" for x in task.values())
                                              for task in pairs.values()),
                comparisons=comparisons,no_new_requests=True)


if __name__=="__main__":
    raw = json.loads((HERE/"TRAINING_BEHAVIOR.json").read_bytes())
    out = summarize(raw)
    (HERE/"TRAINING_BEHAVIOR_PAIRED.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
