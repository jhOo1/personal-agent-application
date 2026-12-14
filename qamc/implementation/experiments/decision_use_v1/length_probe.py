"""Can record length alone allocate the same number of reads and rewrites?"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import median
from zipfile import ZipFile
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require
from support_results import load
import intent_results as new
import priority_results as prior
from profile_roles import extract


def old_inputs(archive):
    roles = extract(archive)
    lengths, medians = {}, {}
    with ZipFile(archive) as z:
        for split, name in (("explicit", "persona"),("implicit", "implicit_persona")):
            path, = [p for p in z.namelist() if p.endswith("/"+split+"_preference/single_testset.json")]
            rows = json.loads(z.read(path))
            require(len(rows)==150, "Different test set")
            for i,r in enumerate(rows):
                require(type(r[name]) is str and r[name].strip(), "Missing text")
                lengths[f"{split}-single-{i:03d}"] = len(r[name])
            medians[split] = {role:median(lengths[k] for k in lengths if roles[k]==role
                                         and k.startswith(split)) for role in sorted(set(roles.values()))}
    return dict(lengths=lengths,medians=medians)


def stats(records, selected):
    chosen = [r for r in records if r["key"] in selected]
    require(len(chosen)==len(selected), "Bad allocation")
    changes = Counter(r["delta"] for r in chosen)
    return dict(wins=changes[1], losses=changes[-1], net=changes[1]-changes[-1],
                written=sum(r["written"] for r in chosen),
                overlaps=sum(r["strict"] for r in chosen))


def compare(records):
    result = {}
    for mode in ("read","rewrite"):
        pool = [r for r in records if mode == "read" or r["written"]]
        selected = {r["key"] for r in pool if r["strict"]}
        bylength = {}
        for name,sign in (("shorter",1),("longer",-1)):
            ordered = sorted(pool,key=lambda r:(sign*r["length"], r["key"]))
            bylength[name] = stats(pool,{r["key"] for r in ordered[:len(selected)]})
        result[mode] = dict(n=len(pool),quota=len(selected),ranked=stats(pool,selected),**bylength)
    return result


def archived(meta):
    ranks = load("priority")
    require(set(meta["lengths"]) == set(ranks) and all(type(v) is int and v>0 for v in
            meta["lengths"].values()),"Invalid measurement")
    base = prior.complete.reconstruct(load("profile_completion"))
    _, trigger = prior.project(base,ranks,"first")
    _, strict = prior.project(base,ranks,"both")
    items = [dict(key=r["label"],length=meta["lengths"][r["label"]],written=r["changed"],
                  strict=r["label"] in strict,
                  delta=r["scores"]["one_record"]["Macro"] - r["scores"]["v41"]["Macro"])
             for r in base if r["label"] in trigger]
    return {style:compare([r for r in items if r["key"].startswith(style)])
            for style in ("explicit","implicit")}


def auxiliary(data):
    meta = load("intent_meta")
    rows = new.prepare(data,meta)
    items = [dict(key=r["label"],length=meta[r["label"]][2],written=bool(r["groups"]["first"]),
                  strict=r["order"]=="BCA",delta=r["scores"]["first"]["Macro"]-r["scores"]["v41"]["Macro"])
             for r in rows if new.policy.should_read(r["action"], r["order"], 1, "first")]
    counts = compare(items)
    require(counts["rewrite"]["longer"]["net"] == new.delta(rows,"long","v41",False)["net"],
            "Mismatched longer-record control")
    return dict(medians={role:median(x[2] for x in meta.values() if x[1]==role) for role in new.ROLES},
                outcomes=counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path)
    p.add_argument("--aux",type=Path)
    p.add_argument("--check",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    if args.archive:
        meta = old_inputs(args.archive)
    elif args.check:
        meta = json.loads(args.check.read_bytes())["release"]
    else:
        p.error("Supply --archive or --check")
    result = dict(release=meta,outcomes=archived(meta))
    if args.aux:
        result["aux"] = auxiliary(json.loads(args.aux.read_bytes()))
    if args.check:
        require(result == json.loads(args.check.read_bytes()),"Changed comparison")
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(meta["medians"])
    for name,item in result["outcomes"].items():
        print(name,item["rewrite"])
    if args.aux:
        print(result["aux"])
