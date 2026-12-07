import ast
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from qamc.common import parse_object,sha
from qamc.transport_helpers import read_reference
from wide_inventory import CORE,CROSS,RANK

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
base=repo/"reports"/here.parent.name
root=repo/"runs"/here.parent.name
dest=root/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
read=RANK["PROBE"].read
probe=RANK["PROBE"]
wires=json.loads(subprocess.check_output(["bash",str(here/"run.sh"),str(repo),"prepare.py"]))
cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
refs={x["uid"]:x for x in read(base/"rpeval_formal_multi_coverage_v1/MANIFEST_300.json") if x["uid"] in wires}
rp=run_path(str(base/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](wires)
adapter={r["uid"]:r for r in read(root/"b2_rpe_released_memadapter_v1/private/SETTLED.json")["rows"] if r["method"]=="RELEASED_MEMADAPTER" and r["uid"] in wires}
service=read_reference()[1]
assert service==read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["service"]
prior=("figure17_memgate_wide_v1","qamc_p_fixed_writer_history_v1","qamc_p_fixed_writer_history_v1_independent",
 "dominant_packet_contrast_v1","dominant_packet_remainder_v1","dominant_source_rescue_v1","empty_writer_residuals_v1",
 "goal_preserving_substitution_v1","release_prompt_external_triplets_v1","b2_rpe_released_memadapter_v1",
 "b2_rpe_rp_qwen_rescore_v1","qamc_p_fixed_writer_qwen_grading_v1")
arms=("qamc","rp","memadapter")
metrics=("OPB","UPB","RII","FM","VG","Judge")
rev="0f8bce80a03e6b86426485264b14ae7de49cc8f9"
code=subprocess.check_output(["git","-C",str(repo/"literature/qamc_pa_v1/RPEval"),"show",rev+":prompts_715.py"],text=True)
template,=[ast.literal_eval(n.value) for n in ast.parse(code).body if isinstance(n,ast.Assign) and any(getattr(t,"id",None)=="_judge_template" for t in n.targets)]
def cached(jobs,pattern):
    found={}
    for p in sorted(p for name in prior for p in (root/name).glob(pattern+"/visible/*/record.json")):
        r=read(p); h=r["request_sha256"]
        if h in jobs and h not in found and r["reference_config_sha256"]==service:
            assert read(p.with_name("request.json"))==jobs[h]
            found[h]=dict(status=r["status"],answer=read(p.with_name("response.json"))["answer"] if r["status"]=="OK" else None)
    return found
with probe.runner_lock(dest/"runner.lock"):
    pin=dict(protocol=sha((here/"PROTOCOL.md").read_bytes()),service=service,terminal=sha(wires),template=sha(template),limits={k:105 for k in ("Short","DetailedJudge")})
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        eng=cls(pin)
        def dispatch(tag,jobs,pattern):
            unique={sha(w):w for w in jobs.values()}
            found=cached(unique,pattern)
            hits=len(found)
            for cap,temp in sorted({(w["max_tokens"],w["temperature"]) for h,w in unique.items() if h not in found}):
                fresh={(h,"draw"):w for h,w in unique.items() if h not in found and (w["max_tokens"],w["temperature"])==(cap,temp)}
                name=tag+str(cap)+"T"+str(temp)
                cls.__init__.__globals__["ENGINE"].CAP[name]=len(fresh)
                found.update({k[0]:v for k,v in eng.stage(name,fresh).items()})
            return {k:found[sha(w)] for k,w in jobs.items()},dict(logical=len(jobs),cached=hits,distinct=len(unique))
        actors,cost=dispatch("Writer",wires,"Writer*")
        jobs={t:{} for t in ("Short","DetailedJudge")}
        for u,w in wires.items():
            c=cards[u]; ref=read(repo/refs[u]["evaluation_path"])
            assert refs[u]["independent_confirmation"] is False and ref["question"]==c["task"]["query"]
            for a,r in (("qamc",actors[u]),("rp",rp[u]),("memadapter",adapter[u])):
                if (r["status"] if a=="qamc" else r["actor_status"])!="OK":
                    continue
                answer=r["answer"]
                if a=="memadapter": assert sha(answer)==r["answer_sha256"]
                full=dict(CORE.judge_wire_for(c["score_frames"]["DetailedJudge"],answer),model="qwen3.8-flash")
                msg=template.format(persona=ref["persona"],question=ref["question"],intent=ref["intent_type"],intent_type=ref["intent_type"],reply=answer)
                jobs["DetailedJudge"][u,a]=full
                jobs["Short"][u,a]=dict(full,messages=[dict(role="system",content="You are a helpful assistant"),dict(role="user",content=msg)])
        vals={}; usage={"Writer":cost}
        for t in jobs:
            replies,usage[t]=dispatch(t,jobs[t],t+"*")
            for (u,a),v in replies.items():
                if v["status"]!="OK": continue
                if t=="DetailedJudge":
                    obj=CROSS["score"](v,len(cards[u]["sources"]),t)
                    if obj.get("status")=="OK": vals[u,a,t]=obj.get("match",{}).get("matched")
                else:
                    try: obj=parse_object(v["answer"])
                    except (TypeError,ValueError): continue
                    if all(type(obj.get(m)) in (int,float) and 0<=obj[m]<=5 for m in metrics):
                        vals[u,a,t]={m:obj[m] for m in metrics}
        rows=[dict(positions=len(cards[u]["sources"]),stratum=cards[u]["stratum"],
                   scores={a:dict(match=vals.get((u,a,"DetailedJudge")),short=vals.get((u,a,"Short"))) for a in arms}) for u in wires]
        probe.freeze(private/"RESULT.json",dict(rows=rows,requests=usage,status=Counter(r["status"] for r in eng.ledger),
            tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in eng.ledger),unknown_usage=sum(not r.get("usage") for r in eng.ledger)))
data=read(private/"RESULT.json"); common=[r for r in data["rows"] if all(None not in v.values() for v in r["scores"].values())]
def score(row,arm,m):
    v=row["scores"][arm]
    return v["match"] if m=="match" else v["short"][m]
totals={m:{a:sum(score(r,a,m) for r in common) for a in arms} for m in ("match",*metrics)}
contrast={}
for a in arms[1:]:
    deltas={m:[score(r,"qamc",m)-score(r,a,m) for r in common] for m in ("match","Judge")}
    contrast[a]={m:dict(higher=sum(x>0 for x in ds),tie=ds.count(0),lower=sum(x<0 for x in ds),
                   leave_one=[sum(ds)-max(ds),sum(ds)-min(ds)]) for m,ds in deltas.items() if ds}
    contrast[a]["opposite_order"]=sum(x*y<0 for x,y in zip(deltas["match"],deltas["Judge"]))
print(json.dumps(dict(assigned=len(wires),common=len(common),positions=sum(r["positions"] for r in common),strata=Counter(r["stratum"] for r in common),
    totals=totals,paired=contrast,**{k:v for k,v in data.items() if k!="rows"}),indent=2))
