"""Local inspection on explicitly exposed tasks; never exports raw evidence."""
import argparse
import ast
import csv
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[3]/"qamc"
BASE=OLD/"data/decision_binding_20261028"
RUN=HERE.parents[2]/"runs"/HERE.parent.name


def inspect(prefix):
    rows=json.loads((HERE/"RESULTS.json").read_bytes())["rows"]
    row,=[r for r in rows if r["uid"].split("/")[-1].startswith(prefix)]
    u=row["uid"]
    source,=[c for c in map(json.loads,(OLD/"reports/qamc_coverage_revision/MANIFEST_48.jsonl").read_text().splitlines()) if c["uid"]==u]
    shared=json.loads((OLD/source["shared_path"]).read_bytes())
    pool={c["id"]:c for c in shared["candidates"]}
    records=[pool[h] for h in shared["retrieved_ids"]]
    with (BASE/"personamem/questions_32k.csv").open(newline="") as f:
        original,=[r for r in csv.DictReader(f) if "personamem/"+r["question_id"]==u]
    possible=ast.literal_eval(original["all_options"])
    print(original["user_question_or_message"])
    print("Reference",original["correct_answer"],"alternatives:",*possible,sep="\n")
    methods=dict(row["subset"])
    if (HERE/"SEMANTIC_RESULTS.json").is_file():
        sem,=[r for r in json.loads((HERE/"SEMANTIC_RESULTS.json").read_bytes())["rows"] if r["uid"]==u]
        methods.update({a:v["ids"] for a,v in sem["options"].items() if v.get("ids") is not None})
        row=sem
    for a,v in row["options"].items():
        print(a,v["letter"],v["status"])
    for i in sorted({i for ids in methods.values() for i in ids}):
        c=records[i]
        print(i+1,[a for a,ids in methods.items() if i in ids],c["id"],c["text"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exposed_uid_prefix")
    inspect(p.parse_args().exposed_uid_prefix)
