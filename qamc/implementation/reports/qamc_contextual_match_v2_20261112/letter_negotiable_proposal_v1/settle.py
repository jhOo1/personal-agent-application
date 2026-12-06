"""Compare native archived controls and replacements, retaining all assignments."""
from collections import Counter
import json
from pathlib import Path
import sys
import hashlib

def read(path):
    return json.loads(path.read_bytes())

def score(s):
    a, n = s["aar_numerator"], s["aar_denominator"]
    m, k = s["mr_numerator"], s["mr_denominator"]
    c = s["task_completeness"]
    return dict(aar=a, applicable=n, mr=m, inappropriate=k, completeness=c,
                joint=int(a==n and m==0 and c==5))

def replay(root):
    tag = Path(__file__).resolve().parent.name
    base = "qamc_contextual_match_v2_20261112"
    runs = root/"runs"/base
    area = runs/tag/"private"
    roster = read(runs/"gate_packet_writer_transfer_v1/private/FROZEN.json")["cards"]
    frozen = read(area/"FROZEN.json")
    data = read(area/"SETTLED.json")
    new = {r["uid"]:r for r in data["rows"]}
    assert new.keys() == frozen["cards"].keys() and set(new) <= roster.keys()
    archived = {r["uid"]: r for r in read(root/"reports"/base/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["method"]=="GEPA_SELECTED_BOUNDS"}
    totals = {k:Counter() for k in ("control","proposal")}
    changes = []
    for u in roster:
        old = archived[u]
        r = new.get(u,old)
        if any(not item.get("score") or item["score"].get("native_status") != "OK" for item in (r, old)):
            continue
        if u in new:
            assert hashlib.sha256(r["answer"].encode()).hexdigest()==r["answer_sha256"]
        a,b=score(old["score"]),score(r["score"])
        totals["control"].update(a)
        totals["proposal"].update(b)
        if u in new:
            query = json.loads(old["actor_request"]["messages"][-1]["content"])["query"]
            changes.append(dict(purpose=query.split("following purpose: ")[1].splitlines()[0], control=a, proposal=b))
    return dict(assigned=len(roster), triggered=len(new), paired_triggers=len(changes),
                totals=totals, triggered_rows=changes, dispatch=data["dispatch"],
                states=Counter(r["status"] for r in data["ledger"]),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"]),
                unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in data["ledger"]))

if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2,sort_keys=True))
