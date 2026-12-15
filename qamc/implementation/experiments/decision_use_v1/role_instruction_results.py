"""Grade decisions on a fixed set of profiles, separating selection from writing."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import intent_results as parent
import profile_roles
from support_results import load
from confirmation_results import require

LOCK = "5da8f439b0c5d0528c373cb3eef1ea20325fb8ce31a61b6727aeec59f5d1f675"
INPUTS = "231c3c2dde21aea99796b3a83d808ba8a9adbaa7e8c008e10f66f92550b05642"
ACTIONS = ("optional","decisive")


def prevalence(archive):
    singles = profile_roles.extract(archive)
    result = {}
    with ZipFile(archive) as z:
        for split in ("explicit","implicit"):
            single = Counter(v for k,v in singles.items() if k.startswith(split+"-"))
            suffix = f"/benchmark_dataset/{split}_preference/multi_testset.json"
            name, = [n for n in z.namelist() if n.endswith(suffix)]
            rows = json.loads(z.read(name))
            require(len(rows)==150 and all(len(r["persona"])==len(r["intent_type"]) for r in rows),
                    "Unexpected multi-preference split")
            code = dict(zip("ABC", profile_roles.ROLES))
            multi = Counter(code[x] for r in rows for x in r["intent_type"])
            result[split] = dict(single=dict(single),multi=dict(multi))
    require(result["explicit"]==result["implicit"],"Split counts diverge")
    return result


def validate(rows, data):
    require(data["version"]==LOCK and data["inputs"]==INPUTS,"Wrong intervention")
    expected = {r["label"] for r in rows if r["groups"]["first"] or
                parent.policy.should_read(r["action"],r["order"],1)}
    observed = data["rows"]
    require(len(expected)==57 and expected==set(observed),"Missing or extra control")
    for rec in observed.values():
        require(set(rec)=={"scores","fresh"} and type(rec["fresh"]) is int
                and 0<=rec["fresh"]<=2 and set(rec["scores"])==set(ACTIONS),"Unpaired trial")
        for score in rec["scores"].values():
            require(set(score)==set(parent.FIELDS) and score["Micro"]==score["Macro"] in (0,1)
                    and all(type(v) is int and 0<=v<=5 for v in score.values()),"Incomplete grade")


def tabulate(rows, data):
    validate(rows,data)
    for r in rows:
        new = data["rows"].get(r["label"],{}).get("scores",{})
        targets = dict(verified=bool(r["groups"]["strict"]),
                       bypass=parent.policy.should_read(r["action"],r["order"],1),
                       broad=bool(r["groups"]["first"]))
        for mode,active in targets.items():
            for a in ACTIONS:
                r["scores"][mode+"_"+a] = new[a] if active else r["scores"]["v41"]
    return rows


def summarize(rows, arm):
    t = Counter()
    for r in rows:
        t.update(r["scores"][arm])
    return dict(n=len(rows),correct=t["Macro"],severity=round(t["Judge"]/len(rows),4),
                underuse=round(t["UPB"]/len(rows),4))


def report(data):
    rows = tabulate(parent.prepare(load("intent"),load("intent_meta")),data)
    results = {}
    for mode, comparator in (("verified","strict"),("bypass","strict"),("broad","first")):
        arms = [mode+"_"+a for a in ACTIONS]
        arms += (["v41","first","plan","flat"] if mode=="broad"
                 else ["v41","strict","strict_plan","strict_flat"])
        if mode=="bypass":
            selected = [r for r in rows if parent.policy.should_read(r["action"],r["order"],1)]
        else:
            selected = [r for r in rows if r["groups"][comparator]]
        by_order = {}
        for order in sorted({r["order"] for r in selected}):
            cell = [r for r in selected if r["order"]==order]
            by_order[order] = {a:summarize(cell,a) for a in arms}
        results[mode] = dict(controls_on=len(selected),within=by_order,
                            panel={a:summarize(rows,a) for a in arms},
                            compiled_minus_control={a:parent.delta(rows,comparator,mode+"_"+a) for a in ACTIONS})
    return dict(fresh=sum(v["fresh"] for v in data["rows"].values()),trials=results)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--archive",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    result = report(json.loads(args.file.read_bytes()))
    if args.archive:
        print("Released reference counts by presentation:",prevalence(args.archive))
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(result==json.loads(args.check.read_bytes()),"Control mismatch")
    for mode,d in result["trials"].items():
        print(mode,d["controls_on"],{a:r["correct"] for a,r in d["panel"].items()},d["compiled_minus_control"])
