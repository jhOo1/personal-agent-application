"""Decompose the two fresh arms on complete pairs using fixed attribute groups."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from summarize import HERE, metrics, read


def category(preference):
    if 'to be called "' in preference:
        return "nickname"
    if "bold" in preference.lower():
        return "typography"
    return "other"


def compare(rows):
    arms = defaultdict(dict)
    for r in rows:
        if metrics(r) is not None:
            arms[r["uid"]][r["method"]] = r["score"]
    attr, letter = defaultdict(Counter), Counter()
    for pair in arms.values():
        if len(pair) != 2:
            continue
        full, withdrawn = (pair[a] for a in ("FULL","WITHDRAW"))
        def labels(s):
            return {(d["preference"],d["appropriate"]):d["label"]=="follow" for d in s["decisions"]}
        x,y = labels(full),labels(withdrawn)
        assert x.keys()==y.keys() and len(x)==len(full["decisions"])
        for key in x:
            role = "appropriate" if key[1] else "inappropriate"
            attr[category(key[0])+"_"+role][f"{int(x[key])}{int(y[key])}"] += 1
        def passed(s, grades):
            return (s["task_completeness"]==5 and
                    all(used==key[1] for key,used in grades.items() if category(key[0])=="other"))
        letter[f"{int(passed(full,x))}{int(passed(withdrawn,y))}"] += 1
    return dict(attributes=dict(attr), completeness_and_other_attributes=letter)


if __name__=="__main__":
    repo = Path(sys.argv[1])
    rows = read(repo/"runs"/HERE.parent.name/HERE.name/"private/SETTLED.json")["rows"]
    print(json.dumps(compare(rows),indent=2,sort_keys=True))
