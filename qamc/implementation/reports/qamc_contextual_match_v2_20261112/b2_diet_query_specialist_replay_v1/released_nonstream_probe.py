"""Test the released RPEval GPT-4.1 client body on the first hashed exposed pair."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path
import json
import sys
import urllib.request

from qamc.common import sha
from qamc.transport_helpers import NoRedirect, atomic_json, read_reference


def probe(repo):
    base=repo/"reports/qamc_contextual_match_v2_20261112"
    runs=repo/"runs"/base.name
    load=lambda p:json.loads(p.read_bytes())
    records={}
    for p in (runs/"qamc_released_rubric_anchor_v1/Released/visible").glob("*/record.json"):
        r=load(p)
        records[r["unit"]["root_id"],r["unit"]["method"]]=p
    assert len(records)==36
    uid=min({u for u,_ in records},key=lambda u:sha(["release-client-probe",u]))
    parse=run_path(str(base/"b2_rpe_author_aggregate_v1/replay.py"))["author_parser"]()
    conf,service=read_reference()
    dest=runs/"released_nonstream_probe_v1"
    dest.mkdir(mode=0o700,exist_ok=False)
    def send(arm):
        orig=records[uid,arm]
        wire=load(orig.with_name("request.json"))
        assert load(orig)["reference_config_sha256"]==service and wire["model"]=="gpt-4.1"
        req={k:wire[k] for k in ("model","messages","temperature")}
        req["stop"]=None
        d=dest/arm
        atomic_json(d/"request.json",req)
        result=dict(status="dispatching")
        atomic_json(d/"receipt.json",result)
        body={**req,**{k:conf[k] for k in ("app","quota_id","user_id","access_key")}}
        http=urllib.request.Request(conf["base_url"].rstrip("/")+"/chat/completions",json.dumps(body).encode(),
                headers={"Authorization":"Bearer "+conf["api_key"],"Content-Type":"application/json"})
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
            with opener.open(http,timeout=150) as resp:
                result["http"]=resp.status
                result["content_type"]=resp.headers.get_content_type()
                data=json.loads(resp.read())
            raw=data["choices"][0]["message"]["content"]
            assert isinstance(raw,str)
            atomic_json(d/"answer.json",raw)
            result.update(model=data.get("model"),usage=data.get("usage"),status="answered")
            parsed=parse(raw)
            keys=("OPB","UPB","RII","FM","VG","Judge")
            result["six_numeric"]=all(type(parsed.get(k)) in (int,float) and 0<=parsed[k]<=5 for k in keys)
            result["match_present"]="match" in parsed
            result["status"]="parsed"
        except Exception as e:
            result.update(status="incomplete",error=type(e).__name__)
            if hasattr(e,"code"): result["http"]=e.code
        atomic_json(d/"receipt.json",result)
        return arm,result
    with ThreadPoolExecutor(2) as pool:
        out=dict(pool.map(send,("anchor","rp")))
    print(json.dumps(out,sort_keys=True,indent=2))


if __name__=="__main__":
    probe(Path(sys.argv[1]).resolve())
