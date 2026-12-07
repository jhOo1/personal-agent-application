"""Aggregate the blinded auxiliary reviews and original grade totals separately."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

private = Path(sys.argv[1])
read = lambda path: json.loads(path.read_bytes())
keys = read(private/"key.json")
prior = private.parents[1]/"six_call_behavior_v1/private"
prior_keys = read(prior/"key.json")

def decode(rows,side_for):
    pairs = {}
    for r in rows:
        side = side_for[r["id"]]
        k = r["id"],int(r["pos"])
        pair = (r[side],r["X" if side=="Y" else "Y"])
        assert k not in pairs and all(s in ("P","F","U") for s in pair)
        pairs[k] = "/".join(pair)
    return pairs

previous = [decode(read(prior/f"review{i}.json"),prior_keys) for i in (1,2)]
prior_loss = {k for k,v in previous[0].items() if v==previous[1][k]=="F/P"}
scores = Counter()
for k in keys.values():
    row=k["scores"]
    scores["positions"]+=row["positions"]
    for method in ("keep","narrow"):
        for t,grade in zip(("detailed","fig14"),row[method],strict=True):
            assert type(grade) is int
            scores[method+"_"+t]+=grade
summary = {}
roster={(tag,int(i)) for tag,k in keys.items() for i in k["exposure"]}
for filename in ("review.json","qwen.json"):
    path=private/filename
    if not path.exists():
        summary[filename]={"status":"missing"}
        continue
    pairs=decode(read(path),{tag:k["side"] for tag,k in keys.items()})
    assert pairs.keys()<=roster
    counts=defaultdict(Counter)
    for tag,i in sorted(roster):
        k=keys[tag]
        exposure,role=k["exposure"][str(i)]
        label=pairs.get((tag,i),"missing")
        counts[role][label]+=1
        counts[role+"_"+exposure][label]+=1
        if (k["prior"],i) in prior_loss:
            counts["previous_agreed_loss_"+exposure][label]+=1
    summary[filename]=counts
cost=Counter()
for path in (private.parent/"Review/visible").glob("*/record.json"):
    r=read(path)
    cost[r["status"]]+=1
    if r.get("usage"):
        cost["reported_tokens"]+=r["usage"]["total_tokens"]
print(json.dumps(dict(tasks=len(keys),excluded=read(private/"exclusions.json"),
                      original_scores=scores,prior_agreed_losses=len(prior_loss),
                      reviewers=summary,auxiliary_qwen=cost),indent=2))
