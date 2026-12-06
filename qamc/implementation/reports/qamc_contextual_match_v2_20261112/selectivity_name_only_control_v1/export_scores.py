"""Export sorted numerical outcomes only, with anonymous grouping for paired comparisons."""
from collections import defaultdict
from pathlib import Path
import json
import sys

from settle import HERE, category, metrics, read


def export(root):
    studies = [("qwen", "selectivity_withdrawal_v1"), ("gpt41", "selectivity_withdrawal_judge_cross_v1"),
               ("qwen", HERE.name)]
    tasks = defaultdict(dict)
    groups = {}
    for judge, folder in studies:
        for r in read(root/folder/"private/SETTLED.json")["rows"]:
            uid=r["uid"]
            key=judge+"_"+r["method"]
            assert key not in tasks[uid] and groups.setdefault(uid,r["group"])==r["group"]
            m=metrics(r)
            compact=None
            if m:
                remaining=[d for d in r["score"]["decisions"] if category(d["preference"])=="other"]
                missed=sum(d["appropriate"] and d["label"]=="do_not_follow" for d in remaining)
                misused=sum(not d["appropriate"] and d["label"]=="follow" for d in remaining)
                compact=[*m[:5],missed,misused]
            tasks[uid][key]=compact
    profiles=defaultdict(list)
    for uid, scores in tasks.items():
        assert len(scores)==5
        profiles[groups[uid]].append(scores)
    order=lambda item: json.dumps(item,sort_keys=True)
    return {"fields":["applicable_used","applicable_total","inappropriate_used","inappropriate_total",
                      "completeness","missed_other_applicable","used_other_inappropriate"],
            "profiles":sorted((sorted(profile,key=order) for profile in profiles.values()),key=order)}


if __name__=="__main__":
    print(json.dumps(export(Path(sys.argv[1])/"runs"/HERE.parent.name),separators=(",",":"),sort_keys=True))
