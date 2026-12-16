"""Validate both frozen writer batches and return anonymous per-question outcomes."""
import json
from itertools import combinations
from statistics import mean
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from support_results import load
from confirmation_results import require
import des2gen_export as export
from replay_selection import report


def rows():
    selected, other = load("selected_direct"), load("direct_allocation")
    require(export.digest(selected)==load("selected_direct_stats")["ledger"],"Selected ledger changed")
    require(other["policy"]=="191bfac7b071deb09ed8b0351d70e025f96c94e8c5901d96871ff87dd57a7ff9"
            and other["roster"]=="c7316a1872ee11dc1779f7e9ff87aab78297161f7ef196bded0a292a54ea2a33",
            "Different additional allocation")
    jobs = load("intent")["rows"]
    labels = {r["label"] for r in jobs}
    require(len(labels)==240,"Repeated assignment")
    rids = {q:i for i,q in enumerate(sorted({r["question"] for r in jobs}))}
    seen = [set(),set()]
    result = []
    for r in jobs:
        k = r["label"]
        after = select = None
        if r["action"] == "NATIVE_EMPTY" and r["order"] in ("BCA","BAC"):
            select = int(r["order"]=="BCA")
            seen[select].add(k)
            arm = (other,selected)[select]["rows"][k]["grade"]
            require(arm["Macro"] == arm["Micro"] in (0,1),"Incomplete grade")
            after = arm["Macro"]
        result.append([rids[r["question"]],select,r["scores"]["v41"]["Macro"],after])
    require(seen[0]==set(other["rows"]) and seen[1]==labels.intersection(selected["rows"]),
            "Missing or misclassified outcomes")
    return result


def files():
    scores = rows()
    outcome = report(scores)
    require(outcome["initial"]==193 and outcome["second_D"]["correct"]==207,
            "Incorrect original or selected total")
    gains = []
    for question in range(40):
        pool = [(s, after-before) for q, s, before, after in scores if q == question and s is not None]
        count = sum(s for s,_ in pool)
        choices = [sum(v for _,v in pick) for pick in combinations(pool, count)]
        gains.append(sum(s*v for s,v in pool) - mean(choices))
    require(sum(x>0 for x in gains)==17 and min(gains)==0 and abs(sum(gains)-15.35)<1e-9,
            "Different within-question allocation")
    require(outcome["ci95"] == [3.64,9.48] and outcome["all"]["correct"] == 177 and
            outcome["uniform_expected_net"] == -1.35, "Allocation replay drift")
    data=json.dumps(scores, separators=(",",":"))+"\n"
    require(sha256(data.encode()).hexdigest()=="854b775204ef93d0ee45bfe2ff73ae7a052e70f1da92a0e5a72c5ab487b43b38",
            "Changed profiles")
    return {"selection.json":data,
            "replay_selection.py": Path(__file__).with_name("replay_selection.py").read_text(encoding="utf8")}


if __name__ == "__main__":
    print(json.dumps(report(json.loads(files()["selection.json"])), indent=2))
