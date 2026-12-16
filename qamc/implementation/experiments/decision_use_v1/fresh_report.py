"""Check pairing and allocation calculations against independent exact enumeration."""
from pathlib import Path
from statistics import mean
from fractions import Fraction
from itertools import combinations
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/"study"))
import package_fresh
import replay_fresh as f
import package_selection

from confirmation_results import require
from support_results import load


def verify(data,ledger,report):
    cases=ledger["rows"]
    require(ledger["rank"]=="008ee45df95654aa6390613df0f942a57106b4ff0921ee3b90816432863c7565",
            "Unexpected roster")
    require(ledger["version"]=="2af0199ed65c36b43084b706545916af1c2185a129418d9b73747ec039e4be7f",
            "Changed execution")
    for judge in ("qwen","deepseek"):
        total=dict.fromkeys(("similar","uniform","short","long"),Fraction())
        chosen=0
        for topic in sorted({row[0] for row in data.values()}):
            ids=[k for k,v in data.items() if v[0]==topic and "scores" in cases[k]]
            if not ids:
                continue
            require(len({cases[k]["answers"]["base"] for k in ids})==1,"Draft not shared")
            n=sum(cases[k]["order"]=="BCA" for k in ids)
            def delta(k):
                row=cases[k]["scores"][judge]
                return row["direct"]["Macro"]-row["base"]["Macro"]
            chosen+=sum(delta(k) for k in ids if cases[k]["order"]=="BCA")
            choices=list(combinations(ids,n))
            for key,rank in (("uniform",lambda k:0),("long",lambda k:len(data[k][-1])),
                             ("short",lambda k:-len(data[k][-1])),
                             ("similar",lambda k:f.similarity(*data[k][2:]))):
                sums=[sum(rank(k) for k in subset) for subset in choices]
                top=max(sums)
                total[key]+=mean(Fraction(sum(delta(k) for k in subset)) for subset,value in
                                 zip(choices,sums) if value==top)
        for key,net in total.items():
            require(abs(float(net)-report[judge][key]["net"])<.00001,"Different comparator")
            require(abs(float(chosen-net)*100/216-report[judge][key]["change"])<.00001,"Different gap")


if __name__=="__main__":
    data=json.loads(package_fresh.files()["fresh_cases.json"])
    ledger=load("fresh_ledger")
    report=f.report(data,ledger)
    report["earlier_controls"]=f.older_controls(package_selection.rows(),load("selection_features"))
    verify(data,ledger,report)
    out=json.dumps(report,indent=2)+"\n"
    path=Path(__file__).with_name("fresh_stats.json")
    if "--save" in sys.argv:
        path.write_text(out,encoding="utf8")
    require(load("fresh_stats")==report,"Different statistics")
    print(out)
