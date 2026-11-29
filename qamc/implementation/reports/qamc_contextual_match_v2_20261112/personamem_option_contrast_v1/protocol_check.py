"""Read-only verification of the exposed native task and evidence projection."""
import ast
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[3]/"qamc"
DATA=OLD/"data/decision_binding_20261028"
PILOT=OLD/"reports/qamc_coverage_revision"
RUN=HERE.parents[2]/"runs"/HERE.parent.name


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(s):
    return " ".join(s.casefold().split())


def read(path):
    return json.loads(path.read_bytes())


def check():
    ids={x["uid"]:x for line in (PILOT/"MANIFEST_48.jsonl").read_text().splitlines()
         if (x:=json.loads(line))["benchmark"]=="personamem"}
    cases={r["uid"]:r for r in read(DATA/"pilot_cases.json") if r["uid"] in ids}
    native=DATA/"personamem"
    fields=[]
    with (native/"questions_32k.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            u="personamem/"+row["question_id"]
            if u not in ids:continue
            sources=read(OLD/ids[u]["shared_path"])
            records={r["id"]:r["text"] for r in sources["candidates"]}
            pool=[records[i] for i in sources["retrieved_ids"]]
            assert len(pool)==len(set(sources["retrieved_ids"]))==24
            history=[m["content"] for m in cases[u]["history"]]
            opts=[normalize(o[3:]) for o in ast.literal_eval(row["all_options"])]
            target=row["correct_answer"].strip().strip("()").lower()
            assert read(DATA/"pilot_references_PRIVATE.json")[u]["correct_answer"].strip().strip("()").lower()==target
            replay={}
            for name,ts in (("prefix",history),("pool",pool)):
                docs=[normalize(t) for t in ts]
                replay[name]=["abcd"[i] for i,o in enumerate(opts) if o and any(o in d for d in docs)]
            dup=[l for l,t in zip("abcd",opts) if opts.count(t)>1]
            fields.append(dict(uid=u,history_turns=len(history),snapshot_records=len(records),selected_pool=len(pool),
                               duplicate_letters=dup,duplicate_includes_target=target in dup,context_id=row["shared_context_id"],
                               current_at_last=normalize(history[-1])==normalize(row["user_question_or_message"]),
                               option_repeated_verbatim=replay,
                               correct_option_in_prefix=target in replay["prefix"],correct_option_in_pool=target in replay["pool"]))
    hashes={p.name:digest(p) for p in (native/"questions_32k.csv",native/"official_inference.py",PILOT/"MANIFEST_48.jsonl")}
    preliminary=RUN/"personamem_option_contrast_v1"/"Actor"
    import sqlite3
    with sqlite3.connect(f"{(preliminary/'samples.sqlite').as_uri()}?mode=ro",uri=True) as c:
        reserved=dict(c.execute("select status,count(*) from samples group by status"))
    meta=[read(f) for f in preliminary.glob("visible/*/record.json")]
    return dict(allocated=len(fields),persona_roots=len({r["root_id"] for r in ids.values()}),
                shared_contexts=len({x["context_id"] for x in fields}),sources=hashes,rows=fields,
                preliminary=dict(reservations=reserved,receipts=Counter(r["status"] for r in meta),
                                 recorded_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in meta),
                                 unreceipted_reservations=sum(reserved.values())-len(meta)))


if __name__=="__main__":
    d=check()
    (HERE/"PROTOCOL_CHECK.json").write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
    print({k:v for k,v in d.items() if k!="rows"})
    print("Duplicate, history repeats, exact target seen in history/pool",
          [sum(bool(x[k]) for x in d["rows"]) for k in ("duplicate_letters","current_at_last","correct_option_in_prefix","correct_option_in_pool")])
