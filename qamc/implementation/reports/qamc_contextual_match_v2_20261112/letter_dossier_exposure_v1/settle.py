"""Publish only aggregate score changes, coverage and physical request counts."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hybrid_des2gen_comparison_v1"))
from replay import measure, read


def settle(repo):
    archive = repo / "runs" / HERE.parent.name / HERE.name / "private"
    data = read(archive / "SETTLED.json")
    roster = defaultdict(dict)
    totals = defaultdict(Counter)
    reference = read(repo / "reports" / HERE.parent.name / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
    old = {r["uid"]:r for r in reference if r["method"]=="GEPA_SELECTED_BOUNDS"}
    counts = Counter()
    transitions = Counter()
    for r in data["rows"]:
        assert r["method"] not in roster[r["uid"]]
        roster[r["uid"]][r["method"]] = r
        counts[r["method"]+"_delivered"] += int(r["actor_status"]=="OK")
    for uid, pair in roster.items():
        assert set(pair)=={"FULL","WITHDRAW"} and pair["FULL"]["actor_request_sha256"]==old[uid]["actor_request_sha256"]
        if not all(r.get("score") for r in pair.values()):
            continue
        counts["paired"] += 1
        for k,r in pair.items():
            totals[k].update(measure(r["score"]))
        a,b=[measure(pair[k]["score"]) for k in ("FULL","WITHDRAW")]
        for k in ("joint","complete","aar","mr"):
            transitions[k+("/up" if b[k]>a[k] else "/down" if b[k]<a[k] else "/same")] += 1
        if old[uid].get("score"):
            counts["archive_comparable"] += 1
            totals["ARCHIVE_ON_COMMON"].update(measure(old[uid]["score"]))
    ledger=data["ledger"]
    return dict(assigned=len(roster),coverage=counts,common_totals=totals,withdraw_relative_to_full=transitions,
                physical=len(ledger),statuses=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in ledger))


if __name__=="__main__":
    print(json.dumps(settle(Path(sys.argv[1])),indent=2))
