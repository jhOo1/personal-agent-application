"""Enumerate already-scored two-track improvements over the frozen writer."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
archive = here.parent / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json"
rows = [r for r in json.loads(archive.read_bytes())["rows"] if r["stratum"] == "B_only"]
assert len(rows) == 24
result = {}
for methods in (["rp"], ["memadapter"], ["rp","memadapter","KEEP","EMPTY"]):
    common = [r for r in rows if all(None not in r["scores"][method] for method in ["old", *methods])]
    wins = []
    for r in common:
        baseline = r["scores"]["old"]
        for method in methods:
            delta = [x-y for x,y in zip(r["scores"][method],baseline)]
            if min(delta)>=0 and max(delta)>0:
                wins.append((r["task_history"],r["group"],method,delta))
    result["+".join(methods)] = dict(common=len(common), positions=sum(r["positions"] for r in common),
        histories=len({w[0] for w in wins}),groups=len({w[1] for w in wins}),comparisons=wins,
        both_strict=len({w[0] for w in wins if min(w[3])>0}))
print(json.dumps(result,indent=2))
