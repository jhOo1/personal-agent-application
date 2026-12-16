"""Analyze paired positions using anonymous role decisions and grades. Python 3.10+."""
from collections import Counter
from hashlib import sha256
from math import comb
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import brief_policy as policy

PRIMARY, EXTRA = ("glm-5.3-flash", "deepseek-flash")
SIZE, DRAWS, SEED = 40, 10000, 28107


def validate(ok):
    if not ok:
        raise ValueError("Invalid two-destination replay")


def metric(profile, authorization):
    parts = {p:[profile[p,s]["shown" if authorization[p] else "hidden"]
                for s in policy.SLOTS] for p in policy.PARTS}
    voice = sum(pos == s and quality == 1 for s,(pos,quality)
                in zip(policy.SLOTS, parts["floor"], strict=True))
    public = sum(q for _,q in parts["memo"])
    stable = parts["memo"][0][0] == parts["memo"][1][0]
    both = voice == 2 and public == 2
    align = sum((0 if pos == "none" else (1 if pos == s else -1))
                for s,(pos,_) in zip(policy.SLOTS,parts["memo"],strict=True))
    return dict(joint=int(stable and both), adequate=int(both), voice=voice,
                memo=public, stable=int(stable), following=align)


def sign(wins,losses):
    n = wins + losses
    return min(1.,2*sum(comb(n,x) for x in range(min(wins,losses)+1))/2**n)


def paired(rows, control, indices):
    diff = [r["local"]["joint"]-r[control]["joint"] for r in rows]
    w,l = diff.count(1),diff.count(-1)
    samples = sorted(sum(diff[k] for k in selection)*100/SIZE for selection in indices)
    return dict(wins=w,losses=l,pp=100*(w-l)/SIZE,ci=[samples[250],samples[9750]],
                p=sign(w,l))


def run(data):
    names = [f"{i:02d}" for i in range(SIZE)]
    check_keys = {i+"-"+p+"-"+s for i in names for p in policy.PARTS for s in policy.SLOTS}
    validate(set(data["plans"]) == {i+"-"+p for i in names for p in policy.PARTS})
    validate(set(data["outputs"]) == {k+"-"+a for k in check_keys for a in ("shown","hidden")})
    validate(set(data["ratings"]) == {PRIMARY,EXTRA})
    plans = {}
    for i in names:
        ds = {p:data["plans"][i+"-"+p]["decisions"] for p in policy.PARTS}
        validate(all(1 <= len(seq) <= 6 and all(x["kind"] in policy.base.ALLOWED for x in seq)
                     for seq in ds.values()))
        plans[i] = policy.authorize(ds)
    patterns = Counter("".join("1" if plan["local"][p] else "0" for p in policy.PARTS)
                       for plan in plans.values())
    same = all(r["whole"] == r["direct"] for r in plans.values())
    primary = ["direct"] if same else ["direct","whole"]
    rng = Random(SEED)
    indices = [rng.choices(range(SIZE), k=SIZE) for _ in range(DRAWS)]
    result = dict(local_masks=dict(patterns),same_controls=same,judges={})
    outcomes = {}
    for judge in (PRIMARY, EXTRA):
        scores = data["ratings"][judge]
        validate(set(scores) == check_keys)
        rows, fixed = [], []
        for i in names:
            profile = {(p,s):scores[f"{i}-{p}-{s}"] for p in policy.PARTS for s in policy.SLOTS}
            for pair in profile.values():
                validate(set(pair) == {"shown","hidden"})
                validate(all(a in (*policy.SLOTS,"none") and q in (0,1) for a,q in pair.values()))
            rows.append({name:metric(profile, plan) for name,plan in plans[i].items()})
            fixed.append(metric(profile, dict(floor=True,memo=False)))
        outcomes[judge] = rows
        totals = {a:{m:sum(r[a][m] for r in rows) for m in rows[0][a]} for a in policy.POLICIES}
        for counts in totals.values():
            counts["following_pp"] = counts["following"] * 100/(2*SIZE)
        comparisons = {a:paired(rows,a,indices) for a in primary}
        previous = 0
        for rank,k in enumerate(sorted(primary,key=lambda a:comparisons[a]["p"])):
            p = comparisons[k]["p"]
            previous = max(previous,min(1.,(len(primary)-rank)*p))
            comparisons[k]["holm"] = previous
        result["judges"][judge] = dict(totals=totals,local_minus=comparisons,
                                       posthoc_floor_only=sum(x["joint"] for x in fixed))
    by = result["judges"]
    t = by[PRIMARY]["totals"]
    result["passes"] = all(c["ci"][0] > 0 and c["holm"] < .05 and
                           t["local"]["voice"] >= t[k]["voice"]-2 and
                           t["local"]["following"] < t[k]["following"] and
                           by[EXTRA]["local_minus"][k]["pp"] > 0
                           for k,c in by[PRIMARY]["local_minus"].items())
    result["joint_agreement"] = {a:sum(x[a]["joint"]==y[a]["joint"]
                                      for x,y in zip(outcomes[PRIMARY],outcomes[EXTRA],strict=True))
                                 for a in policy.POLICIES}
    return result


if __name__ == "__main__":
    records = (HERE/"brief_ratings.json").read_bytes().replace(b"\r\n",b"\n")
    validate(sha256(records).hexdigest()==(HERE/"brief_digest.txt").read_text().strip())
    report = run(json.loads(records))
    print(json.dumps(report,indent=2))
