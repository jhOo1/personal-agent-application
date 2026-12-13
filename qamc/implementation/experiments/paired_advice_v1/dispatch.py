"""Describe the fixed dispatch logic and stage outcomes by path. No API requests."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean
import json
import sys

from run import BASE, entry_render
from integrated_routing import route
from serve_correspondence import correspondence
from serve_specialist import uses_specialist

PERSIST_REVISION = "d2ded18be6d15ebb14008d081a44bd03c20670e4"


def persist(path):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == "6316c83cb569d0dfe2468e970fe181005be00e15587b027141280658666bf7f6"
    tasks=[json.loads(l) for l in raw.splitlines()]
    assigned={}
    for source in ("persist_release_third_qwen_v1","persist_release_remainder_qwen_v1"):
        groups=json.loads((BASE / source / "ROSTER.json").read_bytes())["public_row_indices"]
        for group,indices in groups.items():
            for i in indices:
                assert i not in assigned and tasks[i]["failure_type"]==group
                task=dict(query=tasks[i]["query"],facts=[],current_context="")
                branch=route(task)
                if branch=="advice":
                    if correspondence(task["query"]):
                        branch="strong_gate"
                    elif uses_specialist(task):
                        branch="specialist"
                    else:
                        branch="general"
                assigned[i]=(group,branch)
    assert len(assigned)==199
    return Counter(assigned.values())


def letters():
    draws=json.loads((BASE/"benchpres_qwen_release_components_v1/SCORES.json").read_bytes())
    assert len(draws)==585
    for compiled in (True,False):
        rounds=[[d for d in draws if d["eligible"]==compiled and d["slot"]==t] for t in range(3)]
        counts=[len(rs) for rs in rounds]
        common=[[d for d in rs if all(s is not None for s in d["scores"].values())] for rs in rounds]
        complete=[len(rs) for rs in common]
        print("Compiled" if compiled else "Delegated",counts,complete)
        for arm in ("full_off","selected_off","full_on","selected_on"):
            ratios=[]
            for rows in common:
                stats=Counter(draws=len(rows))
                for r in rows:
                    stats.update(r["scores"][arm])
                    if not compiled:
                        assert all(r["scores"][k]==r["scores"][arm] for k in r["scores"])
                ratios.append([stats[n]/stats[d]*scale for n,d,scale in [
                    ("AAR","applicable",100),("MR","inapplicable",100),("complete","draws",1),("joint","draws",100)]])
            print(arm,*[f"{mean(v):.2f}" for v in zip(*ratios)])


if __name__=="__main__":
    print(persist(Path(sys.argv[1])))
    letters()
