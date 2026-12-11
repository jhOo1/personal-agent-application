"""Reproduce the five-method and three-backbone results from score-only rows."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import argparse
import json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"release_backbone_letter_half_v1"
shared=run_path(str(OLD/"settle.py"))
ARMS, FIELDS, NAMES=shared["RPE"],shared["QUALITY"],shared["NAMES"]
read, digest, table=shared["read"],shared["digest"],shared["rpe_table"]
BACKBONES=("MiniMax","Qwen","GPT")
def extract(research):
    raw=research/"runs"/HERE.parent.name
    private=raw/HERE.name/"private"
    reg=read(private/"registration.json")
    assert reg["model"]=="MiniMax-M2.5" and reg["judge"]=="qwen3.8-flash"
    assert read(private/"finished.json")=={"assigned":1000,"tasks":200}
    assert len(list((private/"scores").glob("*.json")))==1000
    previous=raw/OLD.name/"private"; five=raw/"rpeval_release_five_v1/private"
    assert reg["uids"]==read(previous/"rpe_expansion.json")["uids"]
    catalog=read(research/"reports"/HERE.parent.name/"native_full_coverage_catalog_v1/CURRENT.json")
    by_uid={r["uid"]:r for r in catalog["rows"]}
    prior_gpt=read(OLD/"RPE_THIRD_SCORES.json")
    rows=[]; gpt_replay=[]
    for u in reg["uids"]:
        c=by_uid[u]
        scores={}; status={}
        for a in ARMS:
            key=digest([u,a,0])+".json"
            m=read(private/"scores"/key)
            g=read(previous/"scores"/key)["scores"]
            q=read(five/"scores"/(digest([u,a])+".json"))["scores"]
            scores.update({f"MiniMax/{a}":m["scores"],f"GPT/{a}":g,f"Qwen/{a}":q})
            status[a]=m["status"]
        gpt_replay.append({"track":c["track"],"positions":c["memory_count"],"scores":{a:scores["GPT/"+a] for a in ARMS}})
        rows.append({"row_index":c["row_index"],"track":c["track"],"positions":c["memory_count"],"scores":scores,"status":status})
    assert sorted(gpt_replay,key=digest)==prior_gpt
    return rows

def aggregate(rows):
    coords=read(OLD/"RPE_THIRD_ROSTER.json")
    assert len(rows)==200 and all(sorted(r["row_index"] for r in rows if r["track"]==t)==sorted(ns) for t,ns in coords.items())
    allcols=[b+"/"+a for b in BACKBONES for a in ARMS]
    for r in rows:
        assert set(r["scores"])==set(allcols) and set(r["status"])==set(ARMS)
        for sc in r["scores"].values():
            assert sc.keys()<=set(FIELDS)
            for f,v in sc.items():
                upper=r["positions"] if f=="Micro" else 1 if f=="Macro" else 5
                assert v is None or isinstance(v,int) and 0<=v<=upper
    return {"assigned":200, "per_method_status":{a:dict(Counter(r["status"][a] for r in rows)) for a in ARMS},
            "minimax":table(rows,["MiniMax/"+a for a in ARMS]),
            "minimax_pairwise":{a:table(rows,["MiniMax/QAMC","MiniMax/"+a]) for a in ARMS if a!="QAMC"},
            "cross_backbone_common":table(rows,allcols)}

def native_value(field, numerator, den):
    if not den:return "NA"
    return f"{100*numerator/den:.1f}" if field in ("Micro","Macro") else f"{numerator/den:.2f}"

def report(result):
    lines=["# RPEval with a MiniMax-M2.5 execution backbone", "",
           "The 200 released tasks match the previously registered GPT-4.1 sample. Every method has 200 assignments across four balanced strata. All model-dependent generation stages use MiniMax-M2.5, and all final answers are graded by Qwen3.8-Flash. Micro and Macro are percentages; lower severity is better.", ""]
    for field,title,models in [("minimax","MiniMax execution on common tasks for the five methods",("MiniMax",)),
                               ("cross_backbone_common","Matched tasks across all fifteen backbone and method combinations",BACKBONES)]:
        metrics=result[field]
        lines += ["## "+title,"","| Backbone / method | "+" | ".join(FIELDS)+" |","|---|"+"---:|"*len(FIELDS)]
        for b in models:
            for a in ARMS:
                vals=[native_value(f,metrics[f]["totals"][b+"/"+a],metrics[f]["den"]) for f in FIELDS]
                lines.append("| "+b+" / "+NAMES[a]+" | "+" | ".join(vals)+" |")
        lines.append("| Paired tasks | "+" | ".join(str(metrics[f]["paired"]) for f in FIELDS)+" |")
        lines.append("| Denominator | "+" | ".join(str(metrics[f]["den"]) for f in FIELDS)+" |")
        lines.append("")
    lines += ["## MiniMax coverage", "", "| Method | "+" | ".join(FIELDS)+" |","|---|"+"---:|"*len(FIELDS)]
    for a in ARMS:
        lines.append("| "+NAMES[a]+" | "+" | ".join(str(result["minimax"][f]["coverage"]["MiniMax/"+a]["tasks"])+"/200" for f in FIELDS)+" |")
    statuses = sorted({k for counts in result["per_method_status"].values() for k in counts})
    lines += ["", "## Where assignments ended", "",
              "Every assignment contributes once. A generation that ends before producing an answer has no answer-quality score. A graded answer can still have a missing individual judge field.", "",
              "| Terminal status | " + " | ".join(NAMES[a] for a in ARMS) + " |",
              "|---|" + "---:|" * len(ARMS)]
    for status in statuses:
        counts = [str(result["per_method_status"][a].get(status, 0)) for a in ARMS]
        lines.append("| `" + status + "` | " + " | ".join(counts) + " |")
    common = result["minimax"]["Micro"]["paired"]
    lines += ["", f"All five methods returned a usable Micro score on {common} of the 200 assigned tasks. "
              "The five-way accuracy estimates describe only those shared tasks. "
              "RESULT.json also gives full-allocation bounds that allow every missing score to vary over its legal range."]
    lines += ["", "## QAMC versus each comparator on their shared MiniMax scores", "",
              "The pairing for each comparator can cover different tasks. Counts are descriptive. See the five-way comparison for a single common panel.", "",
              "| Comparator | Tasks (Micro / Macro) | Micro QAMC / comparator | Macro QAMC / comparator |", "|---|---:|---:|---:|"]
    for a,item in result["minimax_pairwise"].items():
        cells = []
        for f in ("Micro","Macro"):
            rec=item[f]
            cells.append(" / ".join(native_value(f,rec["totals"]["MiniMax/"+arm],rec["den"]) for arm in ("QAMC",a)))
        lines.append(f"| {NAMES[a]} | {item['Micro']['paired']} / {item['Macro']['paired']} | {cells[0]} | {cells[1]} |")
    lines+=["","[Protocol](PROTOCOL.md) · [Anonymous score rows](ANONYMOUS.json) · [Counts, missingness bounds, and terminal statuses](RESULT.json)",""]
    return "\n".join(lines)

if __name__=="__main__":
    arg=argparse.ArgumentParser();arg.add_argument("--export",type=Path);args=arg.parse_args()
    rows=extract(args.export.resolve()) if args.export else read(HERE/"ANONYMOUS.json")
    result=aggregate(rows)
    for name,body in [("ANONYMOUS.json",json.dumps(rows,indent=2,sort_keys=True)+"\n"),
                      ("RESULT.json",json.dumps(result,indent=2,sort_keys=True)+"\n"),("READOUT.md",report(result))]:
        dest=HERE/name
        if args.export and not dest.exists():dest.write_text(body)
        assert dest.read_text()==body,name
    print(report(result))
