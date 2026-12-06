"""Reconcile both judges on their own and shared rosters without any new requests."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / "selectivity_withdrawal_v1"))
from summarize import FIELDS, metrics, read
from attribute_contrasts import compare


def totals(rows, ids):
    counted = {arm:Counter() for arm in ("FULL","WITHDRAW")}
    common = []
    bounds = [0,0]
    transitions = Counter()
    for uid in sorted(ids):
        a,b = (metrics(rows[uid,arm]) for arm in counted)
        bounds[0] += (b[-1] if b else 0) - (a[-1] if a else 1)
        bounds[1] += (b[-1] if b else 1) - (a[-1] if a else 0)
        if a is None or b is None:
            continue
        assert a[1:4:2]==b[1:4:2]
        common.append(uid)
        for arm,score in zip(counted,(a,b)):
            counted[arm].update(dict(zip((*FIELDS,"joint"),score)))
        transitions[f"{a[-1]}{b[-1]}"] += 1
    other = compare([rows[u,m] for u in common for m in counted])
    return dict(assigned=len(ids),common=len(common),totals=counted,transitions=transitions,
                joint_delta_bounds=bounds,secondary=other)


def aggregate(previous,current):
    def index(result):
        cells = {(r["uid"],r["method"]):r for r in result["rows"]}
        assert len(cells)==len(result["rows"])==62
        return cells
    a,b = index(previous),index(current)
    assert a.keys()==b.keys()
    assert all(a[k]["answer_sha256"]==b[k]["answer_sha256"] for k in a)
    for key in a:
        if metrics(a[key]) is not None and metrics(b[key]) is not None:
            def rubric(row):
                return [(item["preference"], item["appropriate"]) for item in row["score"]["decisions"]]
            if rubric(a[key]) != rubric(b[key]):
                raise ValueError("Fixed answer has different attribute identities or applicability")
    ids = {u for u,_ in a}
    shared = {u for u in ids if all(metrics(c[u,m]) for c in (a,b) for m in ("FULL","WITHDRAW"))}
    groups = {a[u,"FULL"]["group"] for u in shared}
    profiles = []
    concordance = Counter()
    for u in shared:
        changes = []
        for cells in (a,b):
            changes.append(metrics(cells[u,"WITHDRAW"])[-1] - metrics(cells[u,"FULL"])[-1])
        concordance["/".join(map(str,changes))] += 1
    for group in groups:
        subset = {u for u in shared if a[u,"FULL"]["group"]==group}
        def delta(c):
            return sum(metrics(c[u,"WITHDRAW"])[-1]-metrics(c[u,"FULL"])[-1] for u in subset)
        profiles.append({"letters":len(subset),"qwen_delta":delta(a),"gpt41_delta":delta(b)})
    return {"joint_direction_qwen_then_gpt41":concordance,
            "shared_profile_effects":sorted(profiles,key=lambda v:(v["letters"],v["qwen_delta"],v["gpt41_delta"])),
            "own":{n:totals(c,ids) for n,c in (("qwen",a),("gpt41",b))},
            "shared":{n:totals(c,shared) for n,c in (("qwen",a),("gpt41",b))},
            "transport":Counter(r["status"] for r in current["ledger"]), "dispatch":current["stats"],
            "tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in current["ledger"]),
            "unknown_usage":sum(not r.get("usage") for r in current["ledger"])}


if __name__=="__main__":
    root = Path(sys.argv[1])/"runs"/HERE.parent.name
    print(json.dumps(aggregate(read(root/"selectivity_withdrawal_v1/private/SETTLED.json"),
                               read(root/HERE.name/"private/SETTLED.json")), indent=2))
