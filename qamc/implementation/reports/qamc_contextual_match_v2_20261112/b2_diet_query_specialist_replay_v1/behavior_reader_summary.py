"""Describe behavior grades and their signed correspondence to native Match changes."""
from collections import Counter,defaultdict
import json
from pathlib import Path

root=Path(__file__).resolve().parent
rows=json.loads((root/"BEHAVIOR_READER_RESULTS.json").read_text())["rows"]
assert len(rows)==58 and len({r["item"] for r in rows})==58
archive=json.loads((root/"QWEN_WRITER_CORRECTION.json").read_text())["rows"]
def diffs(r):
    k,e=r["scores"]["KEEP"],r["scores"]["EMPTY"]
    return tuple(None if x is None or y is None else x-y for x,y in zip(k,e))
assert Counter(diffs(r) for r in archive if r["intervened"]) == Counter(
    (r["DetailedJudge"],r["Figure14Judge"]) for r in rows)
for r in rows:
    readings=r["readings"]
    expected=("missing" if not readings else "invalid" if "invalid" in readings
              else readings[0] if readings[0]==readings[1] else "disagree")
    assert len(readings) in (0,2) and expected==r["consensus"]
groups=defaultdict(Counter)
tables={k:defaultdict(Counter) for k in ("DetailedJudge","Figure14Judge")}
for r in rows:
    v=r["consensus"]
    groups[r["group"]][v]+=1
    for track,table in tables.items():
        diff=r[track]
        label="missing" if diff is None else "KEEP more" if diff>0 else "EMPTY more" if diff<0 else "equal"
        table[v][label]+=1
counts=Counter(r["consensus"] for r in rows)
net=counts["KEEP"]-counts["EMPTY"]
unknown=sum(counts[k] for k in ("missing","invalid","disagree","UNCERTAIN"))
out=dict(assigned=len(rows),groups=len(groups),consensus=counts,
         single_order=[Counter(r["readings"][i] for r in rows if r["readings"]) for i in (0,1)],
         groups_with_KEEP=sum(c["KEEP"]>0 for c in groups.values()),
         groups_with_EMPTY=sum(c["EMPTY"]>0 for c in groups.values()),
         net=net,unresolved=unknown,net_bounds=[net-unknown,net+unknown],paired_tables=tables)
print(json.dumps(out,indent=2,sort_keys=True))
