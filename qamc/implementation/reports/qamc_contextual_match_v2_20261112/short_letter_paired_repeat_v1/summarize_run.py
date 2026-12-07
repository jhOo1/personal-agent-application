"""Compare both new writing draws and identify reproduction of old joint wins."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
shared = run_path(str(HERE.parent/"selectivity_withdrawal_v1/summarize.py"))
metrics, read = shared["metrics"], shared["read"]


def summarize(repo):
    base = HERE.parent.name
    root = repo/"runs"/base
    trial = read(root/HERE.name/"private/SETTLED.json")
    physical = read(root/HERE.name/"second_physical/private/SETTLED.json")
    # Drop the logical aliases of the first draw; use the actual second draw.
    rows = [r for r in trial["rows"] if r["method"].endswith("1")] + physical["rows"]
    cells = {(r["uid"],r["method"]):r for r in rows}
    assert all(r["method"].endswith("2") for r in physical["rows"])
    assert trial["stats"]["Writer"]["new_dispatch_slots"] == physical["stats"]["Writer"]["new_dispatch_slots"] == 10
    # Tie each independently generated answer to its actual writer receipt.
    starts = {}
    for folder in (root/HERE.name,root/HERE.name/"second_physical"):
        for path in (folder/"Writer/visible").glob("*/record.json"):
            receipt = read(path)
            uid,arm = (receipt["unit"][field] for field in ("root_id","method"))
            assert (uid,arm) not in starts and receipt["request_sha256"]==cells[uid,arm]["actor_request_sha256"]
            if receipt["status"]=="OK":
                assert read(path.with_name("response.json"))["answer"]==cells[uid,arm]["answer"]
            starts[uid,arm] = receipt["started_unix"]
    assert set(starts)==set(cells)
    ids = sorted({uid for uid,_ in cells})
    for uid in ids:
        for name in ("NATIVE","DIRECT"):
            assert starts[uid,name+"1"] != starts[uid,name+"2"]
            assert cells[uid,name+"1"]["actor_request_sha256"]==cells[uid,name+"2"]["actor_request_sha256"]
    assert len(ids)==5 and len(cells)==20
    old_gate = {r["uid"]:r for r in read(repo/"reports"/base/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["uid"] in ids and r["method"]=="GEPA_SELECTED_BOUNDS"}
    old_direct = {r["uid"]:r for r in read(root/"letter_direct_brevity_v1/private/SETTLED.json")["rows"] if r["uid"] in ids}
    totals = {"NATIVE":Counter(),"DIRECT":Counter()}
    bounds = [0,0]
    repeated = Counter()
    summaries = []
    for uid in ids:
        histories = {name:[] for name in totals}
        signs = []
        for draw in (1,2):
            rows = [cells[uid,name+str(draw)] for name in totals]
            pair = [metrics(r) for r in rows]
            n,d = [v[-1] if v else None for v in pair]
            bounds[0] += (d if d is not None else 0)-(n if n is not None else 1)
            bounds[1] += (d if d is not None else 1)-(n if n is not None else 0)
            for h,v in zip(histories.values(),(n,d)):
                h.append(v)
            if any(v is None for v in pair):
                signs.append(None)
                continue
            signs.append(d-n)
            positions = [tuple((x["preference"],x["appropriate"]) for x in r["score"]["decisions"]) for r in rows]
            assert positions[0]==positions[1]
            short, = [i for i,(pref,applicable) in enumerate(positions[0]) if applicable and "short, simple" in pref.lower()]
            for (key,c),v,r in zip(totals.items(),pair,rows):
                c.update(dict(zip(("aar","aar_den","mr","mr_den","complete","joint"),v)))
                c.update(pairs=1,short=int(r["score"]["decisions"][short]["label"]=="follow"))
        if all(None not in h for h in histories.values()):
            repeated["fully_paired_tasks"] += 1
            for k,h in histories.items():
                repeated[k] += int(all(h))
        old = [metrics(rows[uid])[-1] for rows in (old_gate,old_direct)]
        summaries.append(dict(original=old,native=histories["NATIVE"],direct=histories["DIRECT"],new_differences=signs))
    ledger = trial["ledger"] + physical["ledger"]
    return dict(paired_totals=totals,assigned_joint_difference_bounds=bounds,both_draws=repeated,
                anonymous_tasks=sorted(summaries,key=lambda r:json.dumps(r)),requests=len(ledger),
                statuses=Counter(r["status"] for r in ledger),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
