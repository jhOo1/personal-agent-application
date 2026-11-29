"""Six fixed-input conditions, original PersonaMem option scoring, immutable request ledger."""
import argparse
import ast
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from runpy import run_path
from select_evidence import select

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[1]
OLD = ROOT.parent/"qamc"
SOURCE = OLD/"data/decision_binding_20261028"
RELEASE = SOURCE/"personamem"
ARCHIVE = OLD/"reports/qamc_coverage_revision"
ABORTED = ROOT/"runs"/BASE.name/HERE.name
RUN = ABORTED.with_name(HERE.name+"_top24_run")
PRIVATE = RUN/"private"
ARMS = ("empty","prefix","pool","question","pooled","contrast")
INSTRUCTION = "Find the most appropriate model response and give your final answer (a), (b), (c), or (d) after the special token <final_answer>."
links = run_path(str(BASE/"rpe_generation_contract_crossover_v1/crossover.py"))
engine, probe, sha = [links[k] for k in ("engine","probe","sha")]


def read(path):
    return json.loads(path.read_bytes())


def build():
    roster = {r["uid"]:r for s in (ARCHIVE/"MANIFEST_48.jsonl").read_text().splitlines()
              if (r:=json.loads(s))["benchmark"]=="personamem"}
    assert len(roster)==16 and all(r["previously_exposed"] for r in roster.values())
    cases = {r["uid"]:r for r in read(SOURCE/"pilot_cases.json") if r["uid"] in roster}
    # Explicit allowlist: no evaluation metadata leaves the loader.
    visible = ("user_question_or_message","all_options","shared_context_id","end_index_in_shared_context")
    native = {}
    with (RELEASE/"questions_32k.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            u = "personamem/"+r["question_id"]
            if u in roster:
                native[u] = {k:r[k] for k in visible}
    wanted = {r["shared_context_id"] for r in native.values()}
    contexts = {}
    with (RELEASE/"shared_contexts_32k.jsonl").open() as f:
        for line in f:
            # Only decode records belonging to the known legal-prefix sources.
            key = line.split('"',2)[1]
            if key in wanted:
                contexts[key] = json.loads(line)[key]
    jobs, notes = {}, {}
    for u, ref in sorted(roster.items()):
        c, n = cases[u], native[u]
        prefix = contexts[n["shared_context_id"]][:int(n["end_index_in_shared_context"])]
        messages = [{k:m[k] for k in ("role","content")} for m in prefix]
        assert messages == [{k:m[k] for k in ("role","content")} for m in c["history"]]
        path = OLD/ref["shared_path"]
        shared = read(path)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==ref["shared_sha256"] or sha(shared)==ref["shared_sha256"]
        ids = shared["retrieved_ids"]
        records = {m["id"]:m for m in shared["candidates"]}
        assert len(records)==len(shared["candidates"]) and len(set(ids))==len(ids)==shared["top_k"]==24
        assert ids == [m["id"] for m in shared["candidates"][:24]]
        texts = [records[i]["text"] for i in ids]
        q, raw = n["user_question_or_message"], n["all_options"]
        opts = ast.literal_eval(raw)
        assert len(opts)==4 and all(o.startswith(f"({letter})") for o,letter in zip(opts,"abcd"))
        plain = [o[3:].strip() for o in opts]
        indices = select(q,plain,texts)
        assert indices==select(q,list(reversed(plain)),texts)
        end = {"role":"user","content":q+"\n\n"+INSTRUCTION+"\n\n"+raw}
        for arm in ARMS:
            if arm=="prefix":
                context = messages
            elif arm=="empty":
                context = []
            else:
                ids = list(range(len(texts))) if arm=="pool" else indices[arm]
                context = [{"role":"user","content":"History records, in their frozen order:\n"+json.dumps([texts[i] for i in ids],ensure_ascii=False)}]
            jobs[u,arm] = dict(model="qwen3.8-flash",temperature=0,max_tokens=4096,stream=True,
                               stream_options={"include_usage":True},messages=context+[end])
        notes[u] = dict(root=ref["root_id"],category=ref["category"],subset=indices,records=len(texts),
                        duplicate=len(set(plain))<4,repeated_question=any(m["content"].strip()==q.strip() for m in messages))
    pin = dict(assignments={u:{a:sha(jobs[u,a]) for a in ARMS} for u in sorted(roster)},
               code={p.name:sha(p.read_bytes()) for p in (Path(__file__), HERE/"select_evidence.py",HERE/"PROTOCOL.md", RELEASE/"official_inference.py")},
               service=probe.read_reference()[1],selection=sha(notes))
    return pin, jobs, notes


def execute(pin, jobs):
    engine.RUN=probe.RUN=RUN
    engine.OUT=probe.OUT=PRIVATE
    engine.CAP["Actor"]=len(set(sha(w) for w in jobs.values()))
    with probe.runner_lock(RUN/"runner.lock"):
        out=PRIVATE/"RESPONSES.json"
        if out.exists():
            return
        cachefile=PRIVATE/"CACHE.json"
        if not cachefile.exists():
            found=links["find_matching_service"](jobs,pin["service"])
            cached={sha(jobs[key]):result for key,result in found.items()}
            lookup={sha(w):w for w in jobs.values()}
            db=ABORTED/"Actor/samples.sqlite"
            with sqlite3.connect(f"{db.as_uri()}?mode=ro",uri=True) as con:
                prior=con.execute("SELECT request_sha,request_json,status,unit_key,response_json FROM samples").fetchall()
            for h,raw,status,unit,response in prior:
                if h in lookup:
                    assert json.loads(raw)==lookup[h]
                    if status=="COMPLETE":
                        meta=read(ABORTED/"Actor/visible"/unit/"record.json")
                        assert meta["request_sha256"]==h and meta["status"]=="OK" and meta["reference_config_sha256"]==pin["service"]
                        answer=json.loads(response)["answer"]
                        assert answer==read(ABORTED/"Actor/visible"/unit/"response.json")["answer"] and answer.strip()
                        cached[h]=dict(status="OK",answer=answer,provenance="exact_aborted_namespace_receipt")
                    elif h not in cached:
                        cached[h]=dict(status="PRIOR_RESERVED_DELIVERY_UNKNOWN",answer=None)
            probe.freeze(cachefile,cached)
        cache=read(cachefile)
        wires={(sha(w),"actor"):w for w in jobs.values() if sha(w) not in cache}
        receipts=engine.stage("Actor",wires,dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"]),True,[]) if wires else {}
        bank={h:dict(status=r["status"],answer=r.get("answer")) for (h,_),r in receipts.items()}
        probe.freeze(out,cache|bank)


def parse_author():
    source = ast.parse((RELEASE/"official_inference.py").read_text())
    fn, = [node for node in ast.walk(source) if isinstance(node,ast.FunctionDef) and node.name=="extract_answer"]
    env={"re":re}
    exec(compile(ast.fix_missing_locations(ast.Module([fn],[])),"pinned-author-option-parser","exec"),env)
    return env["extract_answer"]


def summarize(pin, notes):
    bank=read(PRIVATE/"RESPONSES.json")
    refs=read(SOURCE/"pilot_references_PRIVATE.json")
    old={r["uid"]:r["score"]["accuracy"] for l in (ARCHIVE/"CASE_RECORDS.jsonl").read_text().splitlines()
         if (r:=json.loads(l))["benchmark"]=="personamem" and r["method"]=="B2_GatePlus"}
    score=parse_author()
    rows=[]
    for u,n in notes.items():
        options={}
        for a,h in pin["assignments"][u].items():
            r=bank[h]
            parsable=[]
            if r["status"]=="OK" and r["answer"]:
                parsable=[l for l in "abcd" if score(None,r["answer"],l)[0]]
            credit=bool(score(None,r["answer"],refs[u]["correct_answer"])[0]) if r["status"]=="OK" and r["answer"] else None
            options[a]=dict(status=r["status"],letter=parsable[0] if len(parsable)==1 else None,correct=credit)
        rows.append(dict(uid=u,**n,options=options,archived_gate=old[u]))
    led=[read(p) for p in RUN.glob("Actor/visible/*/record.json")]
    assert len(led)+len(read(PRIVATE/"CACHE.json"))==len(bank)
    return dict(rows=rows,scores={a:dict(correct=sum(r["options"][a]["correct"] is True for r in rows),
            valid=sum(r["options"][a]["correct"] is not None for r in rows),
            parsed=sum(r["options"][a]["letter"] is not None for r in rows)) for a in ARMS},
            actual=len(led),cached=len(read(PRIVATE/"CACHE.json")),status=Counter(x["status"] for x in led),
            tokens=sum((x.get("usage") or {}).get("total_tokens") or 0 for x in led),
            unknown_usage=sum((x.get("usage") or {}).get("total_tokens") is None for x in led),
            retries=sum(x["automatic_retries"] for x in led))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("action",choices=["freeze","run","report"])
    action=ap.parse_args().action
    pin,jobs,notes=build()
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    if action=="freeze":
        probe.freeze(PRIVATE/"FREEZE.json",pin)
        print(len(notes),"cases;",len(set(sha(w) for w in jobs.values())),"unique Actor wires")
    else:
        assert read(PRIVATE/"FREEZE.json")==pin
        if action=="run":
            execute(pin,jobs)
        else:
            result=summarize(pin,notes)
            (HERE/"RESULTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
            print({k:v for k,v in result.items() if k!="rows"})
