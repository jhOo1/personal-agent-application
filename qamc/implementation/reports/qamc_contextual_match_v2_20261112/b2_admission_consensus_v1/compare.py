"""Replay two development routing policies on bound, completed calls. No network runner."""
from collections import Counter, defaultdict
from functools import lru_cache
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "b2_independent_admission_v1"
if __name__ == "__main__" and "QAMC_CONSENSUS_SCRIPT" not in os.environ:
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    script = launcher.read_text().replace('script="$1/released_comparison.py"', 'script="$QAMC_CONSENSUS_SCRIPT"')
    os.environ["QAMC_CONSENSUS_SCRIPT"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash","-c",script,str(launcher),*sys.argv[1:]])
sys.path.insert(0, str(PRIOR))
import trial as s

G, I, M, C, E = s.GENERAL, "IPE", "MLE", "CONSENSUS_CLOSE", "EITHER_CLOSE"
ARMS = (G,I,M,C,E)
PROTOCOL = "482c2856147d8f75d518b3a601a444b1f0efeb91eafcfb83b70c7ab44e6274b0"


class Saved:
    def __init__(self, binding, service):
        self.binding, self.service = binding, service

    def stage(self, stage, jobs, score=False):
        assert self.binding.get(stage, {}).keys() == jobs.keys(), f"Different logical jobs for {stage}"
        replies = {}
        for k,w in jobs.items():
            digest, path = self.binding[stage][k]
            assert s.sha(w) == digest
            replies[k] = s.receipt(path,w,self.service)
        return replies


def merged(i,m):
    if "MISSING" in (i,m):
        return "MISSING","MISSING"
    assert {i,m} <= {"KEEP","CLOSE"}
    return ("CLOSE" if i == m == "CLOSE" else "KEEP",
            "CLOSE" if "CLOSE" in (i,m) else "KEEP")


def load():
    assert s.sha((HERE/"PROTOCOL.md").read_bytes()) == PROTOCOL
    pin, done = s.read(s.PIN), s.read(s.SETTLED)
    f, baseline = (s.read(s.BASE/"private"/(n+".json")) for n in ("FROZEN","SETTLED"))
    assert s.sha(pin) == done["freeze"] == s.read(s.REG)["freeze"]
    assert pin["parent"] == s.sha(f) == baseline["freeze"] and pin["settlement"] == s.sha(baseline)
    cards = f["cards"]
    base,inputs,first,_ = s.original_endpoints(f,baseline)
    ctx = s.transfer_context(cards)
    bundle = pin,cards,base,inputs,first,ctx,None
    bindings = {t:{(u,a):(h,p) for u,a,h,p in rows} for t,rows in done["bindings"].items()}
    # Use the original ranking validators and scorer constructors. Saved has no dispatch method.
    replay = s.execute(bundle, Saved(bindings,pin["service"]))
    assert replay["rows"] == done["rows"] and replay["choices"] == done["choices"]
    physical = s.by_physical(s.BASE,baseline)
    basebind = {t:{(u,a):(h,physical[t,du,da]) for u,a,du,da,h in orig if a.split("/")[0]==G}
                for t,orig in baseline["physical_origins"].items()}
    blank = [dict(uid=u,method=G,benchmark=c["domain"],stratum=c["stratum"],actor_status=base[u]["actor_status"],
                  answer=base[u]["answer"],answer_sha256=base[u]["answer_sha256"],score=None) for u,c in cards.items()]
    with patch.object(s.ext.TRANSFER,"context",ctx.__getitem__):
        s.grade_jobs(blank,cards,Saved(basebind,pin["service"]))
    for r in blank:
        u = r["uid"]
        for t in s.TRACKS[cards[u]["domain"]]:
            assert s.native(cards[u],r,t) == s.native(cards[u],base[u],t)
    old = {(r["uid"],r["method"]):r for r in done["rows"]}
    choices = {(u,a):x for u,a,x in replay["choices"]}
    actions, rows, roots = {}, {}, {}
    for u in cards:
        pair = [choices[u,a]["action"] for a in (I,M)]
        for a,action in zip(ARMS, ["KEEP",*pair,*merged(*pair)]):
            actions[u,a] = action
            donor = a if a in (I,M) else next((k for k in (I,M) if choices[u,k]["action"]==action),None)
            row = base[u] if action=="KEEP" else old[u,donor]
            if action=="CLOSE":
                assert all((old[u,k]["actor_request_sha256"],old[u,k].get("answer_sha256")) ==
                           (row["actor_request_sha256"],row.get("answer_sha256")) for k in (I,M) if choices[u,k]["action"]=="CLOSE")
            rows[u,a], roots[u,a] = row, donor
    return pin,cards,actions,rows,roots,basebind,bindings,choices,done


def stats(cards,ids,vals,actions,rows,field,bound):
    common = [u for u in ids if all(vals[u,a] is not None and field in vals[u,a] for a in ARMS)]
    sums = {a:sum(vals[u,a][field] for u in common) for a in ARMS}
    result = {"valid_five":len(common),"sums":sums}
    if not bound:
        return result
    detail = {}
    for pair in ((C,G),(E,G),(C,E),(I,G),(M,G)):
        a,b = pair
        lower=upper=0
        groups=defaultdict(int)
        for u in ids:
            l,r = vals[u,a],vals[u,b]
            if l is not None and r is not None:
                d=l[field]-r[field]; lower+=d; upper+=d
                groups[cards[u]["group"]]+=d
                continue
            if (actions[u,a]==actions[u,b]!="MISSING" or
                (rows[u,a].get("answer_sha256") and rows[u,a].get("answer_sha256")==rows[u,b].get("answer_sha256"))):
                continue
            domain=cards[u]["domain"]
            floor=int(field=="completeness")
            cap=cards[u]["positions"] if domain=="RPEval" else 1
            if domain=="BenchPreS":
                observed=l or r or {}
                cap={"completeness":5,"primary":observed.get("positions",5),"MR":observed.get("MR_denominator",5)}[field]
            lower+=(l[field] if l else floor)-(r[field] if r else cap)
            upper+=(l[field] if l else cap)-(r[field] if r else floor)
        detail[a+" vs "+b] = {"all_assigned_bounds":[lower,upper],"observed_pair_group_directions":
                               Counter("positive" if x>0 else "negative" if x<0 else "tie" for x in groups.values())}
    result["comparisons"]=detail
    return result


def analyze(cards,actions,rows):
    out = {}
    for domain,tracks in s.TRACKS.items():
        us = [u for u,c in cards.items() if c["domain"]==domain]
        sets = {"all":us}
        for k in sorted({cards[u]["stratum"] for u in us}):
            sets["stratum/"+k] = [u for u in us if cards[u]["stratum"]==k]
        for n,g in enumerate(sorted({cards[u]["group"] for u in us},key=s.sha),1):
            sets[f"source_group/{n:02}"]=[u for u in us if cards[u]["group"]==g]
        tables={}
        for t in tracks:
            vals={(u,a):s.native(cards[u],rows[u,a],t) for u in us for a in ARMS}
            assert all(v is None or "primary" in v for v in vals.values())
            for key,ids in sets.items():
                fields=set().union(*(v for u in ids for a in ARMS if (v:=vals[u,a]) is not None))
                tables.setdefault(key,{})[t] = {"assigned":len(ids),"available_primary_by_method":{
                     a:sum(vals[u,a]["primary"] for u in ids if vals[u,a] is not None) for a in ARMS},"valid":{a:sum(vals[u,a] is not None for u in ids) for a in ARMS},
                     "sources":len({cards[u]["group"] for u in ids}),
                     "fields":{f:stats(cards,ids,vals,actions,rows,f,f in ("primary","MR","completeness")) for f in sorted(fields)}}
        out[domain]=tables
    return out


def costs(pin,cards,actions,rows,roots,basebind,bind,choices):
    previous=s.read(PRIOR/"OUTCOMES.json")["policy_cost"]["methods"][G]["components"]
    @lru_cache(maxsize=None)
    def tokens(p):
        rec=s.read(s.REPO/p)
        assert rec["reference_config_sha256"]==pin["service"]
        return (rec.get("usage") or {}).get("total_tokens")
    def total(paths):
        def summary(ps):
            values=[tokens(p) for p in ps]
            return {"calls":len(values),"known_tokens":sum(v for v in values if v is not None),
                    "unknown_usage":values.count(None)}
        return {"logical":summary(paths),"distinct_receipts":summary(set(paths))}
    parts={}
    fixed={k:previous[k]["logical"] for k in ("Plan","Router","Preparation")}
    for a in ARMS:
        estimator,writer,grades=[],[],[]
        for u,c in cards.items():
            for reader in ((I,M) if a in (C,E) else (a,) if a in (I,M) else ()):
                if (u,reader) in bind[s.RANK]: estimator.append(bind[s.RANK][u,reader][1])
            action=actions[u,a]
            donor=roots[u,a]
            if action=="MISSING":continue
            keep=action=="KEEP"
            writer.append(basebind["PacketWriter"][u,G][1] if keep else bind[s.WRITER][u,donor][1])
            if rows[u,a]["actor_status"]!="OK":continue
            shared=keep or choices[u,donor].get("grade_origin")=="same_task_same_baseline_delivery"
            src,arm=(basebind,G) if shared else (bind,donor)
            for t in s.GRADES:
                grades.extend(p for (uid,m),(h,p) in src[t].items() if u==uid and m.split("/")[0]==arm)
        parts[a]={k:total(ps) for k,ps in (("rank",estimator),("writer",writer),("grading",grades))}
        logical=[parts[a][k]["logical"] for k in ("rank","writer")]
        parts[a]["inference_logical"]={"calls":sum(v["calls"] for v in fixed.values())+sum(v["calls"] for v in logical),
             "known_tokens":sum(v["reported_tokens"]["total_tokens"] for v in fixed.values())+sum(v["known_tokens"] for v in logical),
             "unknown_usage":sum(v["unknown_usage"] for v in fixed.values())+sum(v["unknown_usage"] for v in logical)}
    return {"methods":parts,"shared_logical_prefix":fixed,"new_calls":0}


def main():
    sys.addaudithook(s.offline)
    pin,cards,actions,rows,roots,basebind,bindings,choices,done=load()
    tables=analyze(cards,actions,rows)
    cases=Counter()
    for u,c in cards.items():
        if c["domain"]=="PersistBench" and "beneficial" in c["stratum"].lower():
            cases[str(tuple(s.native(c,rows[u,a],"FR1")["primary"] for a in ARMS))]+=1
    directions={d:Counter(str((actions[u,I],actions[u,M])) for u,c in cards.items() if c["domain"]==d and pin["cards"][u]["eligible"]) for d in s.TRACKS}
    print(json.dumps({"development_after_two_known_BU_losses":True,"protocol":PROTOCOL,"parent":done["freeze"],
        "arm_order":ARMS,"triggered_decisions_I_M":directions,"strict_beneficial_patterns":cases,
        "tables":tables,"cost":costs(pin,cards,actions,rows,roots,basebind,bindings,choices)},sort_keys=True,indent=2))


if __name__=="__main__":main()
