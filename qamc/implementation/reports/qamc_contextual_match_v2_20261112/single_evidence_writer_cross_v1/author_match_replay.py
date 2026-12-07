"""Apply the released single-task Match reader to saved development judge replies."""
import ast
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

from trial import read, sha, historical, HERE, EMPTY_ROUTES
from serve_specialist import PROMPTS, core


def pool(folders, service):
    out = {}
    for folder in folders:
        for p in folder.glob("visible/*/record.json"):
            r = read(p)
            if r["status"] == "OK" and r["reference_config_sha256"] == service:
                wire = read(p.with_name("request.json"))
                assert sha(wire)==r["request_sha256"]
                out.setdefault(sha(wire),read(p.with_name("response.json"))["answer"])
    return out


def replay(repo, export_families=False, observe=None):
    reports=repo/"reports"/HERE.parent.name
    root=repo/"runs"/HERE.parent.name
    run=root/HERE.name
    previous=root/"single_development_frozen_system_v2"
    native=root/"single_writer_exposure_v1"
    source=reports/"rpeval_reserved_development_v1"
    release=repo/"literature/qamc_pa_v1/RPEval"
    revision="0f8bce80a03e6b86426485264b14ae7de49cc8f9"
    def upstream(path):
        return subprocess.check_output(["git","-C",str(release),"show",revision+":"+path]).decode()
    evaluator=upstream("generation_task/eval_single.py")
    assert 'if jr.get("match"):\n                match += 1' in evaluator
    func=next(n for n in ast.parse(upstream("utils/utils.py")).body if isinstance(n,ast.FunctionDef) and n.name=="safe_parse_json")
    namespace=dict(json=json,re=re)
    exec(compile(ast.Module(body=[func],type_ignores=[]),"<pinned parser>","exec"),namespace)
    parser=namespace["safe_parse_json"]
    service=read(run/"private/FROZEN.json")["service"]
    tasks=read(source/"PUBLIC_TASKS.json")
    refs=read(source/"EVALUATION_ONLY.json")
    rows=read(run/"private/SETTLED.json")["rows"]
    routes=read(previous/"private/ANSWERS.json")
    assert len(rows)==len(tasks)==16 and all("/reserve_dev_v1/" in u for u in tasks)
    actor=pool([run/"Writer",native/"Writer",*sorted(previous.glob("Wave*"))],service)
    grader=pool([run/"SingleJudge",native/"SingleJudge",previous/"SingleJudge"],service)
    rp={}
    for entry in read(run/"private/Writer_MANIFEST.json")["units"]:
        w=entry["request"]
        pkt=json.loads(w["messages"][1]["content"])
        rp[pkt["query"],tuple(x["text"] for x in pkt["source_evidence"])]=sha(w)
    result={}
    families={}
    audited=Counter()
    for row in rows:
        u=row["uid"]
        task=tasks[u]
        family=families.setdefault(task["query"], [])
        entry=dict(role=row["role"],match={},incomplete=[])
        family.append(entry)
        drafts = {}
        for exposure in ("deployed_exposure","full"):
            keep=exposure=="full" or routes[u]["action"] not in EMPTY_ROUTES
            texts=[task["memories"][0]["text"]] if keep else []
            prompt=core.render(PROMPTS["empty_writer"],dict(QUESTION=task["query"],PERSONAS=json.dumps(texts,ensure_ascii=False),INTENTS="None"))
            request=core.text_request("You are a helpful assistant",prompt,cap=4096)
            for writer,digest in (("native",sha(request)),("rp",rp[task["query"],tuple(texts)])):
                drafts[writer, exposure] = actor[digest]
                wire=dict(historical.evaluate_request(refs[u],actor[digest]),model="qwen3.8-flash")
                j=parser(grader[sha(wire)])
                assert type(j["match"]) is bool
                value=int(j["match"])
                cell=writer+"_"+exposure
                entry["match"][cell]=value
                old=row["scores"][cell]
                if old is not None:
                    assert old==value
                else:
                    entry["incomplete"].append(cell)
                    assert "Judge" not in j
                    audited["incomplete_with_explicit_false" if not value else "incomplete_with_explicit_true"]+=1
                for role in (row["role"],"all"):
                    result.setdefault(role,Counter())[cell]+=value
                audited["logical_cells"]+=1
        if observe is not None:
            observe(task, drafts, entry)
    if export_families:
        assert len(families)==8 and all(len(v)==2 for v in families.values())
        return sorted((sorted(v,key=lambda row:json.dumps(row,sort_keys=True)) for v in families.values()),
                      key=lambda pair:json.dumps(pair,sort_keys=True))
    external={}
    comparison={}
    saved=read(source/"RESULT_ROWS.json")
    external_rows=[r for r in saved if r["method"]=="RPR_PAPER_FULL"]
    assert {r["uid"] for r in external_rows}==set(tasks) and len(external_rows)==16
    for r in external_rows:
        u=r["uid"]
        role=historical.LABELS[refs[u]["intent_type"]]
        if r["statuses"].get("Actor")!="OK":
            external["no_answer"]=external.get("no_answer",0)+1
            continue
        pairs={}
        for method,answer in (("QAMC",routes[u]["answer"]),("RP",r["generation"]["Actor"])):
            wire=dict(historical.evaluate_request(refs[u],answer),model="qwen3.8-flash")
            if sha(wire) not in grader:
                break
            obj=parser(grader[sha(wire)])
            if type(obj.get("match")) is not bool:
                break
            pairs[method]=int(obj["match"])
        if len(pairs)!=2:
            external["no_paired_boolean"]=external.get("no_paired_boolean",0)+1
            continue
        for group in (role,"all"):
            counts=comparison.setdefault(group,Counter())
            counts["pairs"]+=1
            counts.update(pairs)
    return dict(author_revision=revision,match=result,external_native_rp=comparison,external_missing=external,checks=audited,physical_calls=0)


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
