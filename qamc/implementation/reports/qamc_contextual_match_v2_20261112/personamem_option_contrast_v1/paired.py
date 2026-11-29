"""Fully allocated source-paired native scores; usable from the public summaries."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent


def compare(rows, new, old):
    groups=defaultdict(list)
    task=Counter()
    for r in rows:
        a=r["options"][new]["correct"]
        b=r["archived_gate"] if old=="gate" else r["options"][old]["correct"]
        if a is None or b is None:
            change=None
        else:
            change=int(a)-int(b)
        task["unknown" if change is None else {0:"tie",1:"win",-1:"loss"}[change]] += 1
        groups[r["root"]].append(change)
    by_root=Counter()
    for observed in groups.values():
        known=sum(x for x in observed if x is not None)
        missing=observed.count(None)
        label="win" if known>missing else "loss" if -known>missing else "unknown" if missing else "tie"
        by_root[label]+=1
    return dict(tasks=task,roots=by_root)


def report(rows):
    arms=tuple(rows[0]["options"])
    pairs={f"{a}/{b}":compare(rows,a,b) for a in arms for b in (*arms,"gate") if a!=b}
    clean=[r for r in rows if not(r["duplicate"] or r["repeated_question"])]
    recover=[r for r in clean if r["options"]["empty"]["correct"] is False and
             any(r["options"][a]["correct"] is True for a in ("prefix","pool"))]
    return dict(pairs=pairs,clean_ids=[r["uid"] for r in clean],qualifying=[r["uid"] for r in recover],
                qualifying_roots=len({r["root"] for r in recover}),
                semantic_eligible=len({r["root"] for r in recover})>=2,
                duplicates=sum(r["duplicate"] for r in rows), repeated=sum(r["repeated_question"] for r in rows),
                clean_accuracy={a:[sum(r["options"][a]["correct"] is True for r in clean),
                                   sum(r["options"][a]["correct"] is not None for r in clean)] for a in arms},
                root_count=len({r["root"] for r in rows}))


if __name__=="__main__":
    result=report(json.loads((HERE/"RESULTS.json").read_bytes())["rows"])
    if sys.argv[1:]==["--write"]:
        (HERE/"PAIRED.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    else:
        assert result==json.loads((HERE/"PAIRED.json").read_bytes())
    print({k:v for k,v in result.items() if k not in ("pairs","clean_ids")})
