"""Aggregate the three fixed arms and bound the advantage over nickname-only withdrawal."""
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"selectivity_withdrawal_v1"))
from summarize import FIELDS, metrics, read
from attribute_contrasts import category

ARMS = ("FULL","NAME_ONLY","WITHDRAW")


def secondary(r):
    s = r["score"]
    return int(s["task_completeness"]==5 and all(
        (d["label"]=="follow")==d["appropriate"] for d in s["decisions"]
        if category(d["preference"])=="other"))


def reduce(old, new):
    rows = {(r["uid"],r["method"]):r for r in old["rows"]+new["rows"]}
    ids = {u for u,a in rows}
    assert len(ids)==31 and len(rows)==3*len(ids)==len(old["rows"])+len(new["rows"])
    totals = {a:Counter() for a in ARMS}
    switches = Counter()
    reduced = Counter()
    bounds=[0,0]
    profiles={}
    attr={a:Counter() for a in ARMS}
    n=0
    for u in sorted(ids):
        scores = [metrics(rows[u,a]) for a in ARMS]
        b,c = scores[1:]
        bounds[0] += (c[-1] if c else 0) - (b[-1] if b else 1)
        bounds[1] += (c[-1] if c else 1) - (b[-1] if b else 0)
        if any(s is None for s in scores):
            continue
        n+=1
        assert len({(s[1],s[3]) for s in scores})==1
        group, = {rows[u,a]["group"] for a in ARMS}
        profile = profiles.setdefault(group,Counter())
        profile["paired"]+=1
        for a,s in zip(ARMS,scores):
            totals[a].update(dict(zip((*FIELDS,"joint"),s)))
            profile[a]+=s[-1]
            for d in rows[u,a]["score"]["decisions"]:
                if d["label"]=="follow":
                    kind="applied" if d["appropriate"] else "misused"
                    attr[a][kind+"_"+category(d["preference"])]+=1
        switches["".join(str(s[-1]) for s in scores)] += 1
        reduced["".join(str(secondary(rows[u,a])) for a in ARMS)] += 1
    calls=Counter(); tokens=Counter()
    for r in new["ledger"]:
        stage=r["unit"]["stage"]
        calls[stage+"_"+r["status"]]+=1
        tokens[stage]+=(r.get("usage") or {}).get("total_tokens",0)
    ordered=sorted(profiles.values(),key=lambda p:tuple(p[k] for k in ("paired",*ARMS)))
    return dict(assigned=len(ids),common=n,totals=totals,attribute_uses=attr,
                profile_totals=ordered,joint_full_name_withdraw=switches,
                reduced_joint_full_name_withdraw=reduced,withdraw_minus_name_bounds=bounds,
                new_calls=calls,tokens=tokens,stats=new["stats"],
                missing_usage=sum(not r.get("usage") for r in new["ledger"]),
                retries=sum(r["automatic_retries"] for r in new["ledger"]))


if __name__=="__main__":
    root=Path(sys.argv[1])/"runs"/HERE.parent.name
    print(json.dumps(reduce(read(root/"selectivity_withdrawal_v1/private/SETTLED.json"),
                            read(root/HERE.name/"private/SETTLED.json")),indent=2))
