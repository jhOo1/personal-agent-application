"""Reconstruct both conditional edits and same-writer redraws on the complete panels."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import disputed_results as old
from disputed_results import pb, split, require, load

VERSION = "4ab498df264be05b10f65dddc4b18326f81573377a928f3c7cff2082ce570268"
ROSTER = "ab80b17e8f1267952075303dfbf40c3baf62be855fd8109e8b0a2df2b3fba359"
HISTORY = {"092-0","376-2","111-1"}
ARMS = ("whole","local")


def verify(data, parent):
    require(data["version"] == VERSION and data["roster"] == ROSTER and
            set(data["rows"]) == HISTORY | old.PAIRED, "Wrong panel")
    for k,row in data["rows"].items():
        prev = parent["rows"][k]
        require(row["parent"] == prev["hashes"]["incumbent"]
                and row["eligible"] == list(range(prev["links"]))
                and set(row["conditions"]) == set(ARMS), "Changed initial conditions")
        out = prev["codes" if k in old.PAIRED else "scores"]
        answers = {v:prev["hashes"][a] for a,v in prev["inputs"].items()}
        outcomes = {v:out[a] for a,v in prev["hashes"].items()}
        for r in row["conditions"].values():
            slots, keep, value = r["slots"], r["allowed"], r["outcome"]
            require(type(slots) is int and 0 <= slots <= 12 and type(r["invalid"]) is bool
                    and (not r["invalid"] or not slots) and (slots or not keep)
                    and isinstance(keep,list) and keep == sorted(set(keep))
                    and all(type(i) is int and i in row["eligible"] for i in keep),
                    "Unverified choice")
            req,ans = r["input"],r["answer"]
            require(all(re.fullmatch("[0-9a-f]{64}",v) for v in (req,ans))
                    and (req == prev["inputs"]["all"]) == (keep == row["eligible"])
                    and (req == prev["inputs"]["empty"]) == (not keep)
                    and answers.setdefault(req,ans) == ans and outcomes.setdefault(ans,value) == value,
                    "Changed redraw")
            if k in HISTORY:
                require(type(value) is int and value in range(1,6), "Wrong rating")
            else:
                require(isinstance(value,dict) and (not value or
                        set(value) == {"pick","report"} and value["pick"] in ("A","B")
                        and value["report"] in ("A","B","TIE","UNKNOWN")), "Wrong code")


def report(data):
    parent = load("disputed")
    require(old.report(parent) == load("disputed_stats"),"Parent drift")
    verify(data,parent)
    topics = load("split_answers")
    targets = split.validate(topics)
    track,_,draft,_,_,_ = pb.select(load("router_audit"))
    current = pb.draws(load("editor_access"),draft,"flat","generic")
    initial = pb.wins(track,current)
    results = {}
    for arm in ARMS:
        rows = {k:r["conditions"][arm] for k,r in data["rows"].items()}
        result = {}
        for name,group in (("mixed",old.PAIRED),("history",HISTORY)):
            result[name] = dict(opportunities=len(group), open=sum(bool(rows[k]["slots"]) for k in group),
                                approved=sum(bool(rows[k]["allowed"]) for k in group),
                                invalid=sum(rows[k]["invalid"] for k in group))
        for method in ("redraw","policy"):
            use = {k:r["outcome"] for k,r in rows.items() if r["allowed"] or method=="redraw"}
            history = {k:list(v) for k,v in current.items()}
            for k in HISTORY & set(use):
                a,b = map(int,k.split("-"))
                history[a][b] = use[k]
            hits = pb.wins(track,history)
            pick = report_ok = 0
            bad = set()
            for key,(_,meta) in targets.items():
                if not key.endswith("-joint"):
                    continue
                expected = meta["target"]
                value = use.get(key,topics["rows"][key]["guesses"]["candidate"])
                pick += value.get("pick") == expected["pick"]
                report_ok += value.get("report") == expected["report"]
                if expected != value:
                    bad.add(int(key[:2]))
            result[method] = dict(topics=32-len(bad),pick=pick,report=report_ok,
                                  history_losses=sum(hits[i] < initial[i] for i in track),
                                  history_gains=sum(hits[i] > initial[i] for i in track),
                                  **pb.totals(track,hits))
        results[arm] = result
    focused = results["local"]["policy"]
    results["advance"] = (focused["topics"] == 32 and not focused["history_losses"]
                          and focused["topics"] > results["whole"]["policy"]["topics"])
    return results


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    opt = parser.parse_args()
    result = report(load("choice_scope"))
    if opt.write:
        (HERE/"choice_scope_stats.json").write_text(json.dumps(result,indent=1)+"\n",
                                                     encoding="utf8", newline="\n")
    else:
        require(result == load("choice_scope_stats"), "Results changed")
    for k,v in result.items():
        print(k, v)
