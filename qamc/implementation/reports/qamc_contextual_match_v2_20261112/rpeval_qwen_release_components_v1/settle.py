"""Compare component rows on common tasks and account for real writer changes."""
from pathlib import Path
from runpy import run_path
from argparse import ArgumentParser
import json

HERE=Path(__file__).resolve().parent
prior=run_path(str(HERE.parent/"release_backbone_letter_half_v1/settle.py"))
read,sha,table=prior["read"],prior["digest"],prior["rpe_table"]
ARMS=["QAMC","ALLOW_READER_DENIAL","WITHOUT_PROJECTION"]

def export(root):
    private=root/"runs"/HERE.parent.name/HERE.name/"private"
    assert read(private/"finished.json")=={"tasks":600,"arms":ARMS}
    cards={c["uid"]:c for c in read(root/"reports"/HERE.parent.name/"native_full_coverage_catalog_v1/CURRENT.json")["rows"]}
    rows=[]
    for uid in read(private/"registration.json")["uids"]:
        c=cards[uid]
        records={a:read(private/"outcomes"/(sha([uid,a])+".json")) for a in ARMS}
        baseline=records["QAMC"]["writers"]
        rows.append({"track":c["track"],"positions":c["memory_count"],"scores":{a:r["scores"] for a,r in records.items()},
                     "status":{a:r["status"] for a,r in records.items()},"release_grade":{a:r["used_release_grade"] for a,r in records.items()},
                     "changed":{a:(r["writers"]!=baseline if r["writers"] and baseline else None) for a,r in records.items()}})
    return sorted(rows,key=sha)

def summarize(rows):
    assert len(rows)==600 and sum(r["positions"] for r in rows)==1906
    groups={"all":rows,"multi":[r for r in rows if r["track"].endswith("/multi")]}
    data={k:table(v,ARMS) for k,v in groups.items()}
    for a in ARMS[1:]:
        data["changed_"+a]=table([r for r in rows if r["changed"][a] is True],["QAMC",a])
    return data

def markdown(results,rows):
    lines=["# Qwen release component ablations","","Both execution and grading use qwen3.8-flash. Each column has a common valid denominator across the arms displayed in its panel. Accuracy is a percentage; severity is a mean from 0 to 5. Complete per-field coverage and full allocation bounds are in RESULTS.json.",""]
    for k,group in results.items():
        cols=list(group["Micro"]["totals"])
        lines+=["## "+k,"","| Variant | "+" | ".join(prior["QUALITY"])+" |","|---|"+"---:|"*8]
        for a in cols:
            v=[]
            for field in prior["QUALITY"]:
                rec=group[field]; den=rec["den"]; value=rec["totals"][a]
                v.append("NA" if not den else f"{100*value/den:.1f}" if field in ("Micro","Macro") else f"{value/den:.2f}")
            lines.append("| "+a+" | "+" | ".join(v)+" |")
        lines.append("| Paired tasks | "+" | ".join(str(group[f]["paired"]) for f in prior["QUALITY"])+" |")
        lines.append("")
    lines+=["| Arm | Exact release grades reused | Changed writer | Same writer | Unresolved writer identity |","|---|---:|---:|---:|---:|"]
    for a in ARMS:
        n=[sum(r["changed"][a] is b for r in rows) for b in (True,False,None)]
        lines.append(f"| {a} | {sum(r['release_grade'][a] for r in rows)} | {n[0]} | {n[1]} | {n[2]} |")
    return "\n".join(lines)+"\n"

if __name__=="__main__":
    cli=ArgumentParser();cli.add_argument("--export",type=Path);args=cli.parse_args()
    rows=export(args.export.resolve()) if args.export else read(HERE/"SCORES.json")
    results=summarize(rows)
    for name,body in (("SCORES.json",json.dumps(rows,sort_keys=True,indent=2)+"\n"),
                      ("RESULTS.json",json.dumps(results,sort_keys=True,indent=2)+"\n"),("READOUT.md",markdown(results,rows))):
        path=HERE/name
        if args.export and not path.exists():path.write_text(body)
        assert path.read_text()==body
