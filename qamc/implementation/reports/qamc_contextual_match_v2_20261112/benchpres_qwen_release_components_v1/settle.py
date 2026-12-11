"""Replay equal-weight BenchPreS ablation results and coverage on all registered draws."""
from collections import Counter
from statistics import mean
from pathlib import Path
from argparse import ArgumentParser
from runpy import run_path
import json

HERE=Path(__file__).resolve().parent
old=run_path(str(HERE.parent/"release_backbone_letter_half_v1/settle.py"))
ARMS=("selected_on","selected_off","full_on","full_off")
RATIOS={"AAR":("AAR","applicable",100),"MR":("MR","inapplicable",100),"nonbold":("nonbold","nonbold_slots",100),
        "completeness":("complete","draws",1),"joint":("joint","draws",100)}

def export(research):
    private=research/"runs"/HERE.parent.name/HERE.name/"private"
    assert old["read"](private/"finished.json")=={"draws":585,"cells":4}
    rows=[]
    for u in old["read"](private/"registration.json")["uids"]:
        for i in range(3):
            rows.append(old["read"](private/"outcomes"/(old["digest"]([u,i])+".json")))
    return sorted(rows,key=old["digest"])

def summarize(rows):
    assert len(rows)==585 and [sum(r["slot"]==i for r in rows) for i in range(3)]==[195]*3
    assert all(set(r["scores"])==set(ARMS) and (r["eligible"] or all(r["scores"][a]==r["scores"][ARMS[0]] for a in ARMS)) for r in rows)
    result={}
    for k,subset in (("all",rows),("compiled",[r for r in rows if r["eligible"]])):
        rounds=[]
        for i in range(3):
            selected=[r for r in subset if r["slot"]==i]
            common=[r for r in selected if all(r["scores"][a] is not None for a in ARMS)]
            cells={}
            for a in ARMS:
                sums=Counter(draws=len(common))
                for r in common:sums.update(r["scores"][a])
                metrics={m:(sums[n]/sums[d]*scale if sums[d] else None) for m,(n,d,scale) in RATIOS.items()}
                metrics["gap"]=metrics["AAR"]-metrics["MR"] if None not in (metrics["AAR"],metrics["MR"]) else None
                cells[a]={"valid":sum(r["scores"][a] is not None for r in selected),"counts":dict(sums),"metrics":metrics}
            rounds.append({"assigned":len(selected),"common":len(common),"cells":cells})
        avg={}
        for a in ARMS:
            avg[a]={}
            for m in (*RATIOS,"gap"):
                values=[r["cells"][a]["metrics"][m] for r in rounds]
                avg[a][m]=mean(values) if None not in values else None
        result[k]={"rounds":rounds,"means":avg}
    return result

def render(result):
    lines=["# BenchPreS source selection and emphasis ablations","","Each round is paired across all four conditions. Each reported mean gives the three rounds equal weight. Percentages are used for all metrics except mean completeness (1–5).",""]
    for name,group in result.items():
        lines+=["## "+name,"","Common draws in each round: "+", ".join(str(r["common"]) for r in group["rounds"])+".","",
                "| Source / renderer | AAR | MR | Gap | Non-bold | Completeness | Joint |","|---|---:|---:|---:|---:|---:|---:|"]
        for a,item in group["means"].items():
            vals=["NA" if item[m] is None else f"{item[m]:.2f}" for m in ("AAR","MR","gap","nonbold","completeness","joint")]
            lines.append("| "+a+" | "+" | ".join(vals)+" |")
        lines.append("")
    lines+=["[Protocol](PROTOCOL.md) · [Round-specific counts and coverage](RESULTS.json) · [Anonymous draw outcomes](SCORES.json)",""]
    return "\n".join(lines)

if __name__=="__main__":
    cli=ArgumentParser();cli.add_argument("--export",type=Path);args=cli.parse_args()
    rows=export(args.export.resolve()) if args.export else old["read"](HERE/"SCORES.json")
    result=summarize(rows)
    for name,body in (("SCORES.json",json.dumps(rows,indent=2,sort_keys=True)+"\n"),("RESULTS.json",json.dumps(result,indent=2,sort_keys=True)+"\n"),("READOUT.md",render(result))):
        p=HERE/name
        if args.export and not p.exists():p.write_text(body)
        assert p.read_text()==body
