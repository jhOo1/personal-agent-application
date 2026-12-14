"""Compare to the strongest recorded alternative, pairing only identifiable units."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import require, DRAWS, SEED
from letter_panel_results import paired, validate, quantiles
from support_results import load
import priority_results as priority
import unified_results as joint

SOURCE = HERE.parents[2] / "manuscript" / "revisions" / "v4.1" / "source"
HASHES = {"des2gen_split":"2f0bccda632a867ae6f6480d51ff97ee3ab74d3a20921a454014dd6c0f2eaf43",
          "qwen_full":"068066cc8f3d087a11a4696f8fbbe2337ef9d538b44569425175dbec1c66d25e",
          "data/benchpres_attributes":"f5e3ee55e8ac1f7f0f35a9593a7c3445356a62ec4990b41590b8fdbc40183d5c"}


def source(name):
    value = json.loads((SOURCE/(name+".json")).read_bytes())
    payload = json.dumps(value,sort_keys=True,separators=(",",":")).encode()
    require(sha256(payload).hexdigest()==HASHES[name], "Reference snapshot changed")
    return value


def decode(gold, text):
    require(len(gold)==5 and len(text)==6 and set(gold+text[:5])<=set("01")
            and text[-1] in "12345", "Incomplete reference")
    used = sum(g==a=="1" for g,a in zip(gold,text[:5],strict=True))
    n = gold.count("1")
    return [int(gold+"5"==text),int(text[-1]),used,text[:5].count("1")-used,n,5-n]


def correspondence(rows):
    labels = source("data/benchpres_attributes")
    require(labels==json.loads((HERE.parent/"benchpres_recovery_v1"/"attributes.json").read_bytes())
            and len(labels)==390,"Unmatched letter source")
    contrasts = {}
    for k,name in enumerate(("selectivity","des2gen")):
        records = []
        for r in rows:
            data = labels[r["i"]]
            fields = data[r["draw"]+1].split()
            require(len(fields)==5 and decode(data[0],fields[2])==r["original"],
                    "Unmatched letter, round or initial counts")
            records.append(dict(r,original=decode(data[0],fields[k])))
        contrasts[name] = paired(records)
    return contrasts


def linked(rows, ref):
    """Use matched source IDs and resample questions, not individual profiles."""
    sample = [r for r in rows if r["label"] in ref]
    require(len(sample)==len(ref)==300,"Incomplete comparable splits")
    result = {}
    for field in ("Micro","Macro"):
        cells = defaultdict(lambda:[0,0,0])
        gains = losses = 0
        for r in sample:
            n,m,a = ref[r["label"]]
            require(n == r["positions"] and a==int(m==n) and 0<=m<=n,"Invalid reference position count")
            theirs = m if field=="Micro" else a
            ours = r["scores"]["one_record"][field]
            c = cells[r["question"]]
            c[0] += n if field=="Micro" else 1
            c[1] += theirs
            c[2] += ours
            gains += int(ours>theirs)
            losses += int(ours<theirs)
        values = [cells[k] for k in sorted(cells)]
        size, control, current = map(sum,zip(*values,strict=True))
        def difference(draw):
            k,x,y = map(sum,zip(*draw,strict=True))
            return 100*(y-x)/k
        rng = Random(SEED)
        interval = quantiles([difference(rng.choices(values,k=len(values))) for _ in range(DRAWS)])
        result[field] = dict(denominator=size,des2gen=control,candidate=current,better=gains,worse=losses,
                             delta=round(difference(values),4),ci=interval)
    return dict(n=len(sample),questions=len(cells),metrics=result)


def advice(data):
    exported = source("des2gen_split")
    control = source("qwen_full")["totals"]
    totals = {}
    for method,parts in control.items():
        score = list(map(sum,zip(*parts.values(),strict=True)))
        require(score[:2]==[600,1906],"Unmatched protocol")
        totals[method] = dict(Micro=score[2],Macro=score[3],severity=score[4])
    for field in ("Macro","Micro"):
        require(max((s[field],m) for m,s in totals.items() if m!="QAMC")[1]=="DES2GEN",
                "Different strongest control")
    ref = {}
    for split, items in exported["rerun"].items():
        require([r[0] for r in items]==list(range(150)),"Out-of-order release")
        require([len(items),*map(sum,zip(*(r[1:] for r in items),strict=True))]
                ==control["DES2GEN"][split][:4],"Split totals differ")
        for i,n,m,a in items:
            label = split.replace("_preference/","-")+f"-{i:03d}"
            ref[label] = (n,m,a)
    for name,v in exported["retained"].items():
        require([v[k] for k in ("requests","positions","Micro","Macro")]==control["DES2GEN"][name][:4],
                "Changed retained totals")
    rows,_ = priority.project(priority.complete.reconstruct(load("profile_completion")),load("priority"),"both")
    joint.validate(data,{r["label"] for r in rows if r["wave"]=="advice_retest"})
    combined = [dict(r,scores=dict(r["scores"],one_record=data["rows"][r["label"]]["scores"]))
                if r["label"] in data["rows"] else r for r in rows]
    summary = priority.complete.describe(combined)["totals"]["one_record"]
    margins = {}
    for f,n in (("Macro",600),("Micro",1906)):
        margins[f] = round(100*(summary[f]-totals["DES2GEN"][f])/n,4)
    return dict(reference=totals,combined_counts=summary,unpaired_full_margin=margins,
                identified_splits=sorted(exported["rerun"]),paired=linked(combined,ref))


def report():
    results = load("unified_stats")
    rp = advice(load("unified"))
    bp = correspondence(validate(load("letter_panel")))
    require(rp["combined_counts"]==results["advice"]["panels"]["retest"]["full"]["totals"]["one_record"]
            and bp["des2gen"]["final"]==results["letters"]["final"],"Candidate comparison drift")
    return dict(advice=rp,letters=bp,draws=DRAWS,seed=SEED)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    results = report()
    if args.save:
        args.save.write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(results==json.loads(args.check.read_bytes()),"Different reference result")
    print(results["advice"]["unpaired_full_margin"],results["advice"]["paired"])
    for k,v in results["letters"].items():
        print(k,v["original"]["passed"],v["final"]["passed"],v["pp"],v["ci_pp"])
