"""Matched metrics and bounds with anonymized per-profile rows."""
from pathlib import Path
from collections import Counter, defaultdict
import json
import sys

HERE = Path(__file__).resolve().parent
ARMS = ("three", "selected", "gate")


def compare(groups, arms, matching):
    totals = {a: [0]*6 for a in arms}
    by_profile = []
    common = 0
    changes = Counter()
    bounds = [0, 0]
    for group in groups:
        group_delta = 0
        for row in group:
            x,y = (row[a] for a in arms)
            if not (row["same_selected"] and arms[1]=="selected" and x==y):
                bounds[0] += (x[-1] if x else 0) - (y[-1] if y else 1)
                bounds[1] += (x[-1] if x else 1) - (y[-1] if y else 0)
            if any(row[a] is None for a in matching):
                continue
            assert x[1:4:2] == y[1:4:2]
            for arm in arms:
                totals[arm] = [i+j for i,j in zip(totals[arm],row[arm],strict=True)]
            common += 1
            delta = x[-1]-y[-1]
            changes[str(delta)] += 1
            group_delta += delta
        by_profile.append(group_delta)
    return dict(common=common, totals=totals, paired_changes=changes,
                profile_net=sorted(by_profile), allocated_pair_bounds=bounds)


def statistics(groups):
    return {arm+"_"+panel: compare(groups,("three",arm), gate)
            for arm in ARMS[1:] for panel,gate in (("paired",("three",arm)),("all_three",ARMS))}


def export(repo):
    sys.path.insert(0,str(HERE.parent/"selectivity_withdrawal_v1"))
    from summarize import read, metrics
    root = repo/"runs"/HERE.parent.name
    private=root/HERE.name/"private"
    trial=read(private/"SETTLED.json")
    pin=read(private/"FROZEN.json")
    selected={r["uid"]:r for r in read(root/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"] if r["method"]=="WITHDRAW"}
    gate={r["uid"]:r for r in read(repo/"reports"/HERE.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json") if r["method"]=="GEPA_SELECTED_BOUNDS"}
    groups=defaultdict(list)
    assert len({r["uid"] for r in trial["rows"]})==len(trial["rows"])==31
    for r in trial["rows"]:
        u=r["uid"]
        group=groups[r["group"]]
        group.append(dict(three=metrics(r),selected=metrics(selected[u]),gate=metrics(gate[u]),
                          same_selected=r["actor_request_sha256"]==selected[u]["actor_request_sha256"] and r["answer_sha256"]==selected[u]["answer_sha256"]))
    groups=sorted((sorted(g,key=json.dumps) for g in groups.values()),key=json.dumps)
    ledger=trial["ledger"]
    return dict(groups=groups,results=statistics(groups), fields=["appropriate","applicable","misuse","inapplicable","completeness","joint"],
                reused=Counter(pin["reused"].values()), requests=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                unknown_usage=sum(not r.get("usage") for r in ledger),retries=sum(r["automatic_retries"] for r in ledger))


if __name__=="__main__":
    if len(sys.argv)>1:
        print(json.dumps(export(Path(sys.argv[1])),indent=2))
    else:
        data=json.loads((HERE/"RESULTS.json").read_bytes())
        assert statistics(data["groups"])==data["results"]
        print("Verified direct expression writer comparisons.")
