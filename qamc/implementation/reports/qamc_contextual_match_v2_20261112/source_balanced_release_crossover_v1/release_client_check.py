"""Audit exact release requests and test one previously unsubmitted matched source."""
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
import urllib.request
from qamc.common import sha
from qamc.transport_helpers import NoRedirect, atomic_json, read_reference

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
root=repo/"runs"/here.parent.name
previous=root/here.name
assert (previous/"private/RESULT.json").is_file()
with redirect_stdout(io.StringIO()):
    old=run_path(str(here/"trial.py"))
read=old["read"]; probe=old["probe"]
wires=old["wires"]; arms=old["arms"]; service=old["service"]
found=old["cached"]({sha(w):w for w in wires.values()},"Writer*")
for p in previous.glob("Writer*/visible/*/record.json"):
    rec=read(p)
    assert rec["reference_config_sha256"]==service and rec["request_sha256"]==sha(read(p.with_name("request.json")))
    found[rec["request_sha256"]]=dict(status=rec["status"],answer=read(p.with_name("response.json"))["answer"] if rec["status"]=="OK" else None)
verified=set()
for parent in (previous,root/"release_prompt_external_triplets_v1"):
    for p in parent.glob("Short*/visible/*/record.json"):
        rec=read(p)
        if rec["reference_config_sha256"]==service and rec["status"]=="OK":
            verified.add(sha(read(p.with_name("request.json"))["messages"]))
targets={}
for u,w in wires.items():
    ref=read(repo/old["refs"][u]["evaluation_path"])
    assert old["refs"][u]["independent_confirmation"] is False
    for a,row in (("qamc",found[sha(w)]),("rp",old["rp"][u]),("memadapter",old["adapter"][u])):
        if row.get("actor_status",row.get("status"))!="OK":
            continue
        text=old["template"].format(persona=ref["persona"],question=ref["question"],reply=row["answer"],intent=ref["intent_type"],intent_type=ref["intent_type"])
        msg=[dict(role="system",content="You are a helpful assistant"),dict(role="user",content=text)]
        assert sha(msg) in verified
        targets[u,a]=dict(model="gpt-4.1",messages=msg,temperature=0,stop=None)
assert len(targets)==104
release=repo/"literature/qamc_pa_v1/RPEval"
def get(path):
    return subprocess.check_output(["git","-C",str(release),"show",old["rev"]+":"+path],text=True)
source=get("utils/utils.py")
fn,=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="safe_parse_json"]
env={"json":json,"re":re}
exec(compile(ast.Module(body=[fn],type_ignores=[]),"utils/utils.py","exec"),env)
def grade(text):
    try:
        parsed=env["safe_parse_json"](text)
        if all(type(parsed[k]) in (int,float) and 0<=parsed[k]<=5 for k in old["metrics"]):
            return {k:parsed[k] for k in old["metrics"]}
    except (ValueError,KeyError,TypeError,AttributeError):
        pass
    return None
exact=set(); by_message=set()
for folder in (root/"qamc_released_rubric_anchor_v1/Released",root/"rpeval_released_judge_bridge_v1/AuthorShortJudge"):
    for p in folder.glob("visible/*/record.json"):
        rec=read(p); req=read(p.with_name("request.json"))
        if rec["reference_config_sha256"]==service and req["model"]=="gpt-4.1":
            by_message.add(sha(req["messages"]))
for p in (root/"released_nonstream_probe_v1").glob("*/request.json"):
    req=read(p)
    exact.add(sha(req)); by_message.add(sha(req["messages"]))
eligible=[u for u in wires if all((u,a) in targets and sha(targets[u,a]) not in exact for a in arms)]
uid=min(eligible,key=lambda u:sha(["release-client-35-eligibility",u]))
dest=root/"source_balanced_client_check_v1"
private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
conf,svc=read_reference()
assert svc==service
format_only = "--strict-format" in sys.argv
original_private=private
if format_only:
    assert (original_private/"RESULT.json").is_file()
    dest=root/"source_balanced_client_format_v1"
    private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    schema=dict(type="object",properties={metric:dict(type="number",minimum=0,maximum=5) for metric in old["metrics"]},
                required=list(old["metrics"]),additionalProperties=False)
    for a in arms:
        assert targets[uid,a]==read(original_private/a/"request.json")
        targets[uid,a]=dict(targets[uid,a],response_format=dict(type="json_schema",json_schema=dict(name="RPEvalScores",strict=True,schema=schema)))
def send(a):
    req=targets[uid,a]; folder=private/a
    folder.mkdir(exist_ok=False)
    atomic_json(folder/"request.json",req)
    result={"status":"dispatching"}
    atomic_json(folder/"receipt.json",result)
    try:
        body={**req,**{k:conf[k] for k in ("app","quota_id","user_id","access_key")}}
        packet=urllib.request.Request(conf["base_url"].rstrip("/")+"/chat/completions",json.dumps(body).encode(),headers={"Authorization":"Bearer "+conf["api_key"],"Content-Type":"application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(packet,timeout=150) as response:
            result["http"]=response.status
            obj=json.loads(response.read())
        reply=obj["choices"][0]["message"]["content"]
        assert isinstance(reply,str)
        atomic_json(folder/"answer.json",reply)
        result.update(status="answered",grades=grade(reply),usage=obj.get("usage"),returned_model=obj.get("model"))
    except Exception as exc:
        result.update(status="incomplete",error=type(exc).__name__)
    atomic_json(folder/"receipt.json",result)
    return result
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",dict(protocol=sha((here/("FORMAT_PROBE.md" if format_only else "RELEASE_CLIENT_PROTOCOL.md")).read_bytes()),service=service,uid=uid,requests={a:sha(targets[uid,a]) for a in arms}))
    if not (private/"RESULT.json").exists():
        assert not any((private/a).exists() for a in arms), "Existing dispatch; inspect receipts without resending"
        with ThreadPoolExecutor(3) as pool:
            results=list(pool.map(send,arms))
        out=dict(targets=len(targets),distinct=len({sha(t) for t in targets.values()}),
                 exact_prior=sum(sha(t) in exact for t in targets.values()),same_messages_prior=sum(sha(t["messages"]) in by_message for t in targets.values()),eligible_roots=len(eligible),
                 sent=len(results),http_200=sum(r.get("http")==200 for r in results),reply_texts=sum(r["status"]=="answered" for r in results),
                 six_numeric=sum(r.get("grades") is not None for r in results),usage_unknown=sum(not r.get("usage") for r in results),
                 tokens_reported=sum((r.get("usage") or {}).get("total_tokens",0) for r in results),
                 model_id_missing=sum(not r.get("returned_model") for r in results))
        if format_only:
            out={k:v for k,v in out.items() if k not in ("targets","distinct","exact_prior","same_messages_prior","eligible_roots")}
            out["format_adaptation"]=True
        probe.freeze(private/"RESULT.json",out)
    print(json.dumps(read(private/"RESULT.json"),indent=2))
