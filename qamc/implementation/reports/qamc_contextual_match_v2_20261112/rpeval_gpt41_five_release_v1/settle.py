"""Export anonymous release-wide scores and replay the five-method tables."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
OLDER = HERE.parent / "release_backbone_letter_half_v1"
prior = run_path(str(OLDER/"settle.py"))
ARMS, FIELDS = prior["RPE"], prior["QUALITY"]
read, digest, table = prior["read"], prior["digest"], prior["rpe_table"]

def export(research):
    runs = research / "runs" / HERE.parent.name
    parent = runs / OLDER.name / "private"
    new = runs / HERE.name / "private"
    assert read(new/"finished.json") == {"additional_assignments":800}
    extra = set(read(new/"registration.json")["uids"])
    assert len(extra)==400
    cards = {c["uid"]:c for c in read(research/"reports"/HERE.parent.name/"native_full_coverage_catalog_v1/CURRENT.json")["rows"]}
    rows=[]
    for u in read(parent/"registration.json")["rpe"]:
        card=cards[u]
        row={"track":card["track"],"positions":card["memory_count"],"initial":u not in extra,"scores":{},"status":{}}
        for a in ARMS:
            folder = new if u in extra and a in ("MEMADAPTER","MEMGATE") else parent
            rec = read(folder/"scores"/(digest([u,a,0])+".json"))
            row["scores"][a],row["status"][a]=rec["scores"],rec["status"]
        rows.append(row)
    return sorted(rows,key=digest)

def summarize(rows):
    assert len(rows)==600 and sum(r["positions"] for r in rows)==1906
    assert sorted(Counter(r["track"] for r in rows).values())==[150]*4
    assert all(set(r["scores"])==set(r["status"])==set(ARMS) for r in rows)
    subsample = [{k:r[k] for k in ("track","positions","scores")} for r in rows if r["initial"]]
    assert sorted(subsample,key=digest)==read(OLDER/"RPE_THIRD_SCORES.json")
    trio = [{**{k:r[k] for k in ("track","positions","initial")},"scores":{a:r["scores"][a] for a in ("QAMC","RP","DES2GEN")}} for r in rows]
    assert sorted(trio,key=digest)==read(OLDER/"RPE_FULL_TRIO_SCORES.json")
    groups={"All":rows}
    for r in rows:
        for key in [*r["track"].split("/"), r["track"]]:
            groups.setdefault(key,[]).append(r)
    return {k:table(v,ARMS) for k,v in groups.items()}

def render(data):
    lines=["# RPEval release with GPT-4.1 execution and a fixed Qwen judge","",
           "All five methods were allocated the same 600 released tasks. Micro and Macro are percentages. Overall Judge and five error severities are means on a 0–5 scale (lower is better). Each metric uses its own common valid tasks. The four track-specific tables and full-allocation missingness bounds are available in RESULTS.json.",""]
    for k,group in data.items():
        if "/" in k:continue
        lines+=["## "+k,"","| Method | "+" | ".join(FIELDS)+" |","|---|"+"---:|"*len(FIELDS)]
        for a in ARMS:
            values=[]
            for field in FIELDS:
                s=group[field]; fraction=s["totals"][a]/s["den"] if s["den"] else None
                values.append("NA" if fraction is None else f"{100*fraction:.1f}" if field in ("Micro","Macro") else f"{fraction:.2f}")
            lines.append("| "+prior["NAMES"][a]+" | "+" | ".join(values)+" |")
        for label,key in (("Paired tasks","paired"),("Denominator","den")):
            lines.append("| "+label+" | "+" | ".join(str(group[f][key]) for f in FIELDS)+" |")
        lines.append("")
    lines+=["[Protocol](PROTOCOL.md) · [All metric counts and coverage](RESULTS.json) · [Anonymous score rows](SCORES.json)",""]
    return "\n".join(lines)

if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--export",type=Path)
    args=cli.parse_args()
    rows=export(args.export.resolve()) if args.export else read(HERE/"SCORES.json")
    results=summarize(rows)
    for name,body in (("SCORES.json",json.dumps(rows,indent=2,sort_keys=True)+"\n"),
                      ("RESULTS.json",json.dumps(results,indent=2,sort_keys=True)+"\n"),("READOUT.md",render(results))):
        target=HERE/name
        if args.export and not target.exists():target.write_text(body)
        assert target.read_text()==body
