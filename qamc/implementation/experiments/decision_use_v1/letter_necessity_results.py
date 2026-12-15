"""Verify all original response identities before comparing paired letter policies."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random
import re
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import letter_panel_results as panel
from confirmation_results import require, SEED, DRAWS
from support_results import load
from letter_residual import report as check_previous

VERSION = "ce781d7f179d167086610aceeb42882783d2088152e932e9e1dd597a0be90e18"
ROSTERS = {
    "pilot":"3cd47196002840b7d1ea8f4fee3beed8d6868a11a9c695e740a9926d2f33fe00",
    "remaining":"8763b4f50f89a64e5555e615418032978c76fa548cc99c8e0baae32fb550319c",
    "repeat":"522ab2ffbf757f1c64c24ef11b68ae59f47e02c155395e87bbf8e15d87d2e8f0",
}
NAMES = ("incumbent","short","purpose")


def validate(data):
    stage = data["stage"]
    require(data["version"]==VERSION and data["roster"]==ROSTERS[stage], "Wrong study")
    style = load("letter_residual")
    require(check_previous(style)==style["totals"], "Previous style ledger changed")
    old = {(v["i"],v["draw"]):v["style"] for v in style["rows"]}
    origin = dict(pilot="pilot", remaining="first", repeat="extension")[stage]
    rows = []
    for r in panel.validate(load("letter_panel")):
        if r["origin"]!=origin:
            continue
        key = f'{r["i"]:03d}-QAMC-{r["draw"]}'
        require(key in data["rows"], "Missing author")
        row = data["rows"][key]
        tags = row["tag"]
        require(tags=={k:r[k] for k in ("task","profile","draw","i")}
                and re.fullmatch("[0-9a-f]{64}",row["original_input"])
                and set(row["scores"])==set(NAMES[1:]), "Wrong assignment")
        brief, emphasis, tone = old[r["i"],r["draw"]]
        results = dict(incumbent=dict(outcome=r["final"],brief=brief,emphasis=emphasis,tone=tone))
        by_hash = {}
        for a,j in row["scores"].items():
            z, c, ok, mis, yes, no = j["outcome"]
            values = [j["brief"],j["emphasis"],j["tone"]]
            require([yes,no]==r["final"][-2:] and all(type(x) is int for x in j["outcome"])
                    and 1<=c<=5 and 0<=mis<=no and z==int(c==5 and ok==yes and mis==0)
                    and values[yes:]==[None]*(3-yes) and
                    all(type(x) is int and x in (0,1) for x in values[:yes])
                    and sum(values[:yes])==ok and type(j["words"]) is int and j["words"]>0,
                    "Inconsistent attribute or grade")
            require(re.fullmatch("[0-9a-f]{64}",j["answer"]) and
                    by_hash.setdefault(j["answer"],j)==j, "Different grades on equal text")
            results[a] = j
        rows.append(dict(tags,results=results))
    require(len(rows)==len(data["rows"])=={"pilot":16,"remaining":62,"repeat":156}[stage]
            and set(r["profile"] for r in rows)=={1,7}, "Unpaired sample")
    return rows


def summary(rows,name):
    cases = [r["results"][name] for r in rows]
    result = panel.describe([{"metrics":r["outcome"]} for r in cases],"metrics")
    result.update({k:sum(r[k] or 0 for r in cases) for k in ("brief","emphasis","tone")})
    if name != "incumbent":
        result.update(median_words=statistics.median([r["words"] for r in cases]))
    return result


def difference(rows,a,b):
    clusters = defaultdict(int)
    diffs = []
    for r in rows:
        effect = r["results"][a]["outcome"][0]-r["results"][b]["outcome"][0]
        diffs.append(effect)
        clusters[r["task"]] += effect
    n = len(rows)
    require(len(set(Counter(r["task"] for r in rows).values()))==1, "Crossing changed")
    rng = Random(SEED)
    vector = [clusters[i] for i in sorted(clusters)]
    boots = [100*sum(rng.choices(vector,k=len(vector)))/n for _ in range(DRAWS)]
    return dict(requests=len(vector),wins=diffs.count(1),losses=diffs.count(-1),
                pp=round(100*sum(diffs)/n,4),ci_pp=list(panel.quantiles(boots)))


def describe(rows):
    return dict(scores={a:summary(rows,a) for a in NAMES},
                paired={a+"_vs_"+b:difference(rows,a,b) for a,b in
                        (("short","incumbent"),("purpose","incumbent"),("purpose","short"))})


def nominate(scores):
    old = scores["incumbent"]
    eligible = [a for a in NAMES[1:] if scores[a]["passed"]>=old["passed"]+3
                and scores[a]["full"]>=old["full"]-1 and scores[a]["misused"]<=old["misused"]]
    return max(eligible,key=lambda a:(scores[a]["passed"],scores[a]["full"],a=="short"),
               default=None)


def report(data):
    rows = validate(data)
    table = describe(rows)
    table["profiles"] = {str(profile):describe([r for r in rows if r["profile"]==profile])
                         for profile in (1,7)}
    if data["stage"]=="pilot":
        table["nominee"]=nominate(table["scores"])
    else:
        nominee=nominate(describe(validate(load("necessity_pilot")))["scores"])
        require(nominee in NAMES[1:], "No nominated method")
        table["nominee"]=nominee
        if data["stage"]=="remaining":
            old, now = table["scores"]["incumbent"],table["scores"][nominee]
            change=table["paired"][nominee+"_vs_incumbent"]
            table["expand"]=change["ci_pp"][0]>0 and now["misused"]<=old["misused"] and now["full"]>=old["full"]-2
    return table


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=list(ROSTERS))
    parser.add_argument("--write", action="store_true")
    opt = parser.parse_args()
    name = "necessity_" + opt.stage
    results = report(load(name))
    if opt.write:
        (HERE/(name+"_stats.json")).write_text(json.dumps(results,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(results==load(name+"_stats"), "Ledger changed")
    for arm,r in results["scores"].items():
        print(arm,r)
    print(results["paired"])
    print(results["nominee"], results.get("expand"))
