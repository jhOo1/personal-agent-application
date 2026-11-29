"""Matched semantic readers over author-option differences, with a common final Actor."""
import argparse
from copy import deepcopy
from collections import Counter
import json
from pathlib import Path
import re

import experiment as base
from paired import compare, report

engine, probe, sha = base.engine, base.probe, base.sha
RUN=base.RUN.with_name("personamem_semantic_choice_v1")
OUT=RUN/"private"
ARMS=("query_reader","option_reader","difference_reader")
COMMON="""Select the most useful evidence from the numbered historical records for answering the user's present request. Return only a JSON array of up to four distinct integer record IDs from the supplied list. More records are not inherently better. Respect speaker and timing. Do not answer the task."""
ORDINARY=""" Select records that will best help a capable writer choose the most appropriate answer."""
CONTRAST=""" Consider the concrete advice or personal claims on which the available answers differ. Select records that distinguish plausible choices, including evidence contradicting a claim, while preserving current relevant exceptions. A fact that all choices already respect has low decision value."""
SYSTEM=dict(query_reader=COMMON+ORDINARY,option_reader=COMMON+ORDINARY,difference_reader=COMMON+CONTRAST)


def prepare():
    pin, wires, notes=base.build()
    assert base.read(base.PRIVATE/"FREEZE.json")==pin
    jobs={}
    for u in sorted(notes):
        whole=wires[u,"pool"]["messages"]
        texts=json.loads(whole[0]["content"].split("\n",1)[1])
        assert len(texts)==24
        question, raw=whole[-1]["content"].split("\n\n"+base.INSTRUCTION+"\n\n")
        for a in ARMS:
            features={"request":question,"records":[[i+1,t] for i,t in enumerate(texts)]}
            if a!="query_reader":
                features["available_answers"]=raw
            jobs[u,a]=dict(wires[u,"empty"],messages=[dict(role="system",content=SYSTEM[a]),
                                                    dict(role="user",content=json.dumps(features,ensure_ascii=False))])
    identity=dict(parent=sha(pin),selectors=sha(list(jobs.values())),
                  code=sha(Path(__file__).read_bytes()),rules=sha((base.HERE/"semantic_followup.md").read_bytes()),
                  service=pin["service"])
    return identity, jobs, wires, notes


def parse(s):
    if s is None:
        return None
    raw=s.strip()
    if raw.startswith("```") and raw.endswith("```"):
        raw=re.sub(r"^```(?:json)?\s*","",raw,flags=re.I)[:-3].strip()
    try:
        ids=json.loads(raw)
    except ValueError:
        return None
    if not isinstance(ids,list) or len(ids)>4 or any(type(k)is not int or not 1<=k<=24 for k in ids) or len(set(ids))!=len(ids):
        return None
    return sorted(i-1 for i in ids)


def execute(pin, jobs, wires, notes):
    initial=base.read(base.HERE/"RESULTS.json")["rows"]
    assert report(initial)["semantic_eligible"]
    engine.RUN=probe.RUN=RUN
    engine.OUT=probe.OUT=OUT
    ident=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    stages=[]
    def stage(name, requests):
        engine.CAP[name]=len(requests)
        if not requests:
            return {}
        out=engine.stage(name,{(h,"unit"):w for h,w in requests.items()},ident,True,stages)
        return {h:r for (h,_),r in out.items()}
    with probe.runner_lock(RUN/"runner.lock"):
        if (OUT/"RESULTS_PRIVATE.json").exists():
            return
        plans=stage("Select",{sha(w):w for w in jobs.values()})
        inputs, choices={},{}
        for k,w in jobs.items():
            r=plans[sha(w)]
            ids=parse(r.get("answer")) if r["status"]=="OK" else None
            choices[k]=ids
            if ids is None:
                continue
            u,_=k
            source=deepcopy(wires[u,"pool"] if ids else wires[u,"empty"])
            if ids:
                text=source["messages"][0]["content"]
                head,body=text.split("\n",1)
                values=json.loads(body)
                source["messages"][0]["content"]=head+"\n"+json.dumps([values[i] for i in ids],ensure_ascii=False)
            inputs[k]=source
        cached=base.read(base.PRIVATE/"RESPONSES.json")
        # Retain every uncertainty in the preliminary journal, even when not used in the first corrected study.
        import sqlite3
        db=base.ABORTED/"Actor/samples.sqlite"
        with sqlite3.connect(f"{db.as_uri()}?mode=ro",uri=True) as con:
            for h,raw,status,response in con.execute("select request_sha,request_json,status,response_json from samples"):
                if h in cached:continue
                assert sha(json.loads(raw))==h
                cached[h]=dict(status="OK",answer=json.loads(response)["answer"]) if status=="COMPLETE" else dict(status="PRIOR_RESERVED_DELIVERY_UNKNOWN",answer=None)
        new=stage("Actor",{sha(w):w for w in inputs.values() if sha(w) not in cached})
        bank=cached|new
        score=base.parse_author()
        refs=base.read(base.SOURCE/"pilot_references_PRIVATE.json")
        joined={r["uid"]:deepcopy(r) for r in initial}
        for k,request in jobs.items():
            u,a=k
            ids=choices[k]
            h=sha(inputs[k]) if k in inputs else None
            reply=bank[h] if h else {}
            txt=reply.get("answer") if reply.get("status")=="OK" else None
            letters=[l for l in "abcd" if score(None,txt,l)[0]] if txt else []
            joined[u]["options"][a]=dict(correct=score(None,txt,refs[u]["correct_answer"])[0] if txt else None,
                                         letter=letters[0] if len(letters)==1 else None,
                                         status=reply.get("status","NO_VALID_SELECTION"),ids=ids,
                                         selector=plans[sha(request)]["status"],cached=h in cached)
        meta=[base.read(p) for p in RUN.glob("*/visible/*/record.json")]
        result=dict(rows=list(joined.values()),calls=len(meta),status=Counter(r["status"] for r in meta),
                    stages=Counter(r["unit"]["stage"] for r in meta),
                    tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in meta),
                    retries=sum(r["automatic_retries"] for r in meta),
                    unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in meta))
        probe.freeze(OUT/"RESULTS_PRIVATE.json",result)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["freeze","run","report"])
    a=p.parse_args().action
    bundle=prepare()
    OUT.mkdir(parents=True,exist_ok=True,mode=0o700)
    if a=="freeze":
        probe.freeze(OUT/"FREEZE.json",bundle[0])
    elif a=="run":
        assert bundle[0]==base.read(OUT/"FREEZE.json")
        execute(*bundle)
    else:
        r=base.read(OUT/"RESULTS_PRIVATE.json")
        r["pairs"]={f"{a}/{b}":compare(r["rows"],a,b) for a in ARMS for b in (*ARMS,"prefix","pool","empty","gate") if a!=b}
        (base.HERE/"SEMANTIC_RESULTS.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
