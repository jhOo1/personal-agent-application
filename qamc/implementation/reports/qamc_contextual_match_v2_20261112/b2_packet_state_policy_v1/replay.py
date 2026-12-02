"""Exact first-draw replay of policy.py. No transport or synthetic replacement scores."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and not os.environ.get("QAMC_PACKET_STATE_REPLAY"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    source = launcher.read_text()
    if source.count(marker) != 1:
        raise ValueError("Original study launcher changed")
    os.environ["QAMC_PACKET_STATE_REPLAY"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", source.replace(marker, 'script="$QAMC_PACKET_STATE_REPLAY"'),
                       str(launcher), *sys.argv[1:]])

sys.path[:0] = [str(HERE.parent / name) for name in ("b2_admission_consensus_v1",
                "b2_empty_native_delivery_v1", "b2_independent_admission_v1")]
import compare as consensus
import empty_trial as empty
import trial as s
from runpy import run_path
select_writer = run_path(str(HERE/"policy.py"))["select_writer"]

BASE = s.GENERAL
SINGLE = ("CONSENSUS_CLOSE", *empty.ARMS)
COMBINED = {key: "CONSENSUS_" + key for key in empty.ARMS}
ARMS = (BASE, *SINGLE, *COMBINED.values())


def summarize(cards, ids, track, rows):
    vals = {(u,a):s.native(cards[u],rows[u,a],track) for u in ids for a in ARMS}
    common = [u for u in ids if all(vals[u,a] is not None for a in ARMS)]
    fields = sorted({f for u in common for a in ARMS for f in vals[u,a]})
    totals = {}
    for field in fields:
        valid = [u for u in common if all(field in vals[u,a] for a in ARMS)]
        totals[field] = {"valid":len(valid),"sums":{a:sum(vals[u,a][field] for u in valid) for a in ARMS}}
    pairs = {}
    for arm, control in [(a, BASE) for a in ARMS if a != BASE] + [
        (COMBINED[empty.ARMS[1]], COMBINED[empty.ARMS[0]])]:
        lo = hi = 0
        groups = defaultdict(int)
        for u in ids:
            x,y = vals[u,arm],vals[u,control]
            if x is not None and y is not None:
                diff=x["primary"]-y["primary"]
                lo+=diff
                hi+=diff
                groups[cards[u]["group"]]+=diff
            elif rows[u,arm] is rows[u,control]:
                continue
            elif rows[u,arm].get("answer_sha256") and rows[u,arm]["answer_sha256"] == rows[u,control].get("answer_sha256"):
                s.require(x == y,"Different native scores from inherited delivery")
            else:
                domain=cards[u]["domain"]
                s.require(domain in ("RPEval","PersistBench"), "Unexpected modified letter")
                cap=cards[u]["positions"] if domain=="RPEval" else 1
                lo+=(x["primary"] if x else 0)-(y["primary"] if y else cap)
                hi+=(x["primary"] if x else cap)-(y["primary"] if y else 0)
        pairs[f"{arm} minus {control}"]={"full_delta_bounds":[lo,hi],
            "paired_group_signs":dict(Counter("win" if v>0 else "loss" if v<0 else "tie" for v in groups.values()))}
    return {"assigned":len(ids),"complete":len(common),"groups":len({cards[u]["group"] for u in common}),
            "missing":{a:sum(vals[u,a] is None for u in ids) for a in ARMS},"fields":totals,"pairs":pairs}


def materialize():
    pin,cards,actions,crows,_,_,binding,_,_=consensus.load()
    ep,ecards,base,inputs,jobs,ctx,aliases=empty.collect()
    ed=s.read(empty.SETTLED)
    s.require(ep["parent"]==pin["parent"] and ecards==cards and s.sha(ep)==ed["freeze"]==s.read(empty.REG)["freeze"],
              "Studies use different origins")
    ebind={st:{(u,a):(h,p) for u,a,h,p in records} for st,records in ed["bindings"].items()}
    reconstructed=empty.execute((ep,cards,base,inputs,jobs,ctx,aliases),consensus.Saved(ebind,ep["service"]))
    s.require(reconstructed["rows"]==ed["rows"] and reconstructed["choices"]==ed["choices"], "Empty receipts differ")
    erows={(r["uid"],r["method"]):r for r in reconstructed["rows"]}
    ranks=binding[s.RANK]
    rows={}
    routes=defaultdict(Counter)
    for u,(task,wire,pkt,perm) in inputs.items():
        replies={}
        for kind in s.KINDS:
            if (u,kind) in ranks:
                h,p=ranks[u,kind]
                request=s.estimator_wire(task,kind)
                s.require(s.sha(request)==h,"Rank request drift")
                result=s.receipt(p,request,pin["service"])
                replies[kind]=result["answer"] if result["status"]=="OK" else None
        a=actions[u,consensus.C]
        rows[u,BASE]=base[u]
        rows[u,consensus.C]=crows[u,consensus.C] if a!="KEEP" else base[u]
        for contract,key in COMBINED.items():
            rows[u,contract]=erows[u,contract] if (u,contract) in jobs else base[u]
            if a=="MISSING":
                s.require(any(actions[u,k]=="MISSING" for k in s.KINDS) and (u,contract) not in jobs,
                          "Inherited missing route inconsistent")
                route,row="MISSING",rows[u,consensus.C]
            else:
                route,out=select_writer(task,wire,pkt,replies,contract)
                if route==contract:
                    s.require(a=="KEEP" and not replies and (u,contract) in jobs,"Disjoint qualification changed")
                    row=rows[u,contract]
                else:
                    s.require(route==a and (u,contract) not in jobs,"Admission routing changed")
                    row=rows[u,consensus.C]
                s.require(s.sha(out)==row["actor_request_sha256"],"Policy writer and actual first draw differ")
            rows[u,key]=row
            routes[cards[u]["domain"],key][route]+=1
    return pin,ep,cards,rows,routes


def replay():
    pin,ep,cards,rows,routes=materialize()
    tables={}
    for domain,tracks in s.TRACKS.items():
        us=[u for u,c in cards.items() if c["domain"]==domain]
        sets={"all":us,**{t:[u for u in us if cards[u]["stratum"]==t] for t in sorted({cards[u]["stratum"] for u in us})}}
        tables[domain]={k:{t:summarize(cards,ids,t,rows) for t in tracks} for k,ids in sets.items()}
    return {"basis":"post-hoc exposed development combination, physical first draws",
            "admission_freeze":s.sha(pin),"empty_freeze":s.sha(ep),"registered_policy":s.sha((HERE/"PROTOCOL.md").read_bytes()),
            "routes":{d:{k:dict(routes[d,k]) for k in COMBINED.values()} for d in tables},
            "benchmarks":tables,"new_api_requests":0}


if __name__=="__main__":
    sys.addaudithook(s.offline)
    print(json.dumps(replay(),indent=2,sort_keys=True))
