"""Check the sequential reader rule with real responses and account for changed execution."""
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from collections import Counter

HERE=Path(__file__).resolve().parent
if not os.environ.get("QAMC_LAZY_REPLAY"):
    launcher=HERE.parent/"b2_rpe_released_memadapter_v1/trial.sh"
    os.environ["QAMC_LAZY_REPLAY"]=str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",launcher.read_text().replace('script="$1/released_comparison.py"','script="$QAMC_LAZY_REPLAY"'),str(launcher)])
replay=run_path(str(HERE/"replay.py"))
s=replay["s"]
sys.addaudithook(s.offline)
next_writer=run_path(str(HERE/"lazy_writer.py"))["next_writer"]
pin,ep,cards,rows,_=replay["materialize"]()
baseline=s.read(s.BASE/"private/SETTLED.json")
base,inputs,_,_=s.original_endpoints(s.read(s.BASE/"private/FROZEN.json"),baseline)
done=s.read(s.SETTLED)
rank={(u,a):(h,p) for u,a,h,p in done["bindings"][s.RANK]}
used=set()
counts=Counter()
recovery=[]
recovery_tokens=[]
physical=s.by_physical(s.BASE,baseline)
base_writer={u:physical["PacketWriter",du,da] for u,a,du,da,_ in baseline["physical_origins"]["PacketWriter"] if a==s.GENERAL}
contract="EMPTY_NATIVE"
for uid,(task,wire,packet,_) in inputs.items():
    def get(kind,request):
        k=uid,kind
        assert k not in used
        used.add(k)
        h,p=rank[k]
        assert s.sha(request)==h
        return s.receipt(p,request,pin["service"])
    action,target=next_writer(task,wire,packet,get,contract)
    expected=rows[uid,"CONSENSUS_EMPTY_NATIVE"]
    if expected["actor_status"]!="MISSING_ESTIMATOR" and expected.get("actor_request_sha256"):
        assert s.sha(target)==expected["actor_request_sha256"]
        counts["same_physical_writer"]+=1
    else:
        assert action=="KEEP" and target==wire and base[uid]["actor_status"]=="OK"
        rec=s.read(s.REPO/base_writer[uid])
        assert rec["request_sha256"]==s.sha(wire) and rec["reference_config_sha256"]==pin["service"]
        recovery_tokens.append(rec["usage"]["total_tokens"])
        recovery.append({t:s.native(cards[uid],base[uid],t) for t in s.TRACKS[cards[uid]["domain"]]})
        counts["recovered_from_missing"]+=1
unused=rank.keys()-used
assert all(a=="MLE" for u,a in unused) and len(rank)==216 and len(used)==130
original_calls=3*len(cards)+len(rank)+len(cards)-1
assert original_calls==1079
saved=[s.read(s.REPO/rank[k][1]) for k in unused]
print(json.dumps({"assigned":len(cards),"outcomes":counts,"ranking_calls":{"original":len(rank),"sequential":len(used)},
                  "skipped_known_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in saved),
                  "skipped_unknown_usage":sum(not r.get("usage") for r in saved),"recovered_baseline_scores":recovery,
                  "added_writer_tokens":sum(recovery_tokens),"cold_inference_calls":{"parallel":original_calls,"sequential":original_calls-len(unused)+len(recovery)},"cloud_calls_in_replay":0},indent=2,sort_keys=True))
