"""Offline results. Require all original and all triggered outcomes."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editor_access_results as pb
import split_results as split
from support_results import load
from confirmation_results import require

VERSION = "15feb3520e645b30ad3d8e25f05d7185827d7f2e430eae856377b0093245b285"
ROSTER = "705fceee8a3764ce7a52e48f854c94c7556b662dab3c7584a70c91e58fa4d547"
CONDITIONS = ("incumbent","empty","all","verified","policy")
HISTORY = set("003-2 004-0 004-1 004-2 012-1 092-0 096-0 096-1 096-2 111-1 126-1 126-2 141-1 141-2 376-2".split())
PAIRED = {f"{i}-{j}-joint" for i in (12,13) for j in (0,1)}


def verify(ledger, previous, draws):
    require(ledger["version"] == VERSION and ledger["roster"] == ROSTER
            and set(ledger["rows"]) == HISTORY | PAIRED, "Wrong candidate or intervention set")
    for key,row in ledger["rows"].items():
        n,m = row["links"],row["restored"]
        req, answer = row["inputs"],row["hashes"]
        require(type(n) is type(m) is int and 0 <= m <= n and n > 0 and
                type(row["invalid"]) is bool and (not row["invalid"] or not m),
                "Invalid decision")
        require(set(req) == {"verified","empty","all"} and set(answer) == set(CONDITIONS)
                and all(re.fullmatch("[a-f0-9]{64}",v) for v in [*req.values(),*answer.values()]),
                "Unknown projection")
        require(req["all"] != req["empty"] and (req["all"]==req["verified"])==(m==n)
                and (req["empty"]==req["verified"])==(m==0), "Missing control")
        require(answer["policy"]==answer["verified" if m else "incumbent"], "Wrong fallback")
        if key in HISTORY:
            i,j = map(int,key.split("-"))
            values = row["scores"]
            require(row["group"]=="history" and values["incumbent"]==draws[i][j]
                    and all(type(v) is int and 1<=v<=5 for v in values.values()), "Grade mismatch")
        else:
            old = previous["rows"][key]
            values = row["codes"]
            require(row["group"]=="paired" and values["incumbent"]==old["guesses"]["candidate"]
                    and answer["incumbent"]==old["hashes"]["candidate"]
                    and all(not v or set(v)=={"pick","report"} and v["pick"] in ("A","B")
                            and v["report"] in ("A","B","TIE","UNKNOWN") for v in values.values()),
                    "Different original code")
        require(set(values)==set(CONDITIONS),"Incomplete experiment")
        by_text, by_request = {}, {}
        for a,r in req.items():
            require(by_request.setdefault(r,answer[a])==answer[a], "Mismatched duplicate call")
        for a,h in answer.items():
            require(by_text.setdefault(h,values[a])==values[a], "Mismatched score")


def report(ledger):
    old = load("split_answers")
    refs = split.validate(old)
    t,g,draft,_,_,_ = pb.select(load("router_audit"))
    current = pb.draws(load("editor_access"),draft,"flat","generic")
    initial = pb.wins(t,current)
    require(pb.totals(t,initial)["passes"]==[200,186,98], "Changed benchmark")
    verify(ledger,old,current)
    rows = ledger["rows"]
    profiles = {}
    for a in CONDITIONS:
        history = {i:list(v) for i,v in current.items()}
        for label in HISTORY:
            i,j = map(int,label.split("-"))
            history[i][j] = rows[label]["scores"][a]
        hits = pb.wins(t,history)
        correct = Counter()
        missed = set()
        for key,(_,meta) in refs.items():
            if not key.endswith("-joint"):
                continue
            gold = meta["target"]
            value = rows[key]["codes"][a] if key in PAIRED else old["rows"][key]["guesses"]["candidate"]
            correct["pick"] += value.get("pick")==gold["pick"]
            correct["report"] += value.get("report")==gold["report"]
            if gold!=value:
                missed.add(int(key[:2]))
        profiles[a]=dict(topics=32-len(missed), **correct, **pb.totals(t,hits),
                         history_gains=sum(hits[i]>initial[i] for i in t),
                         history_losses=sum(hits[i]<initial[i] for i in t))
    require(profiles["incumbent"]["topics"]==30, "Incorrect starting panel")
    result = profiles["policy"]
    counts = {}
    for kind,keys in [("paired", PAIRED), ("history", HISTORY)]:
        counts[kind] = dict(eligible=len(keys), authorized=sum(rows[k]["restored"]>0 for k in keys),
                 invalid=sum(rows[k]["invalid"] for k in keys),
                 proposals=sum(rows[k]["links"] for k in keys),
                 admitted=sum(rows[k]["restored"] for k in keys))
    return dict(counts=counts, panels=profiles, next_test=result["topics"]==32 and
                result["report"]==64 and result["passes"]==profiles["incumbent"]["passes"])


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    data=report(load("disputed"))
    if args.write:
        (HERE/"disputed_stats.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")
    else:
        require(data==load("disputed_stats"), "Results changed")
    print(data["counts"])
    for arm,row in data["panels"].items():
        print(arm,row)
    print("Proceed to independent test:",data["next_test"])
