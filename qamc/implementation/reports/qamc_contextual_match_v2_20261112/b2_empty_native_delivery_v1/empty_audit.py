"""Score-blind dispatch eligibility and exact development receipt replay. Never dispatch."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
if __name__=="__main__" and not os.environ.get("QAMC_EMPTY_NATIVE_AUDIT"):
    script=HERE.parent/"b2_rpe_released_memadapter_v1/trial.sh"
    old='script="$1/released_comparison.py"'
    launcher=script.read_text()
    assert launcher.count(old)==1
    os.environ["QAMC_EMPTY_NATIVE_AUDIT"]=str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",launcher.replace(old,'script="$QAMC_EMPTY_NATIVE_AUDIT"'),str(script),*sys.argv[1:]])

from empty_delivery import writer_options
from count_gap import rel, read, keyed, physical, receipt, guarded_delivery, sha, require, READ, DYNAMIC, ROOT, offline
from open_contract import contracts
from downstream import journals, historical
from closure_audit import transfer_context, GradeCapture
from regression import grade_jobs
from packet_outcomes import native, TRACKS

DOMAINS=("RPEval","BenchPreS","PersistBench")
ARMNAMES=("EMPTY_NATIVE","EMPTY_PLAIN","OPEN_COMPACT")


def compile_options(wire,packet):
    require(json.loads(wire["messages"][1]["content"])==packet,"Packet differs from actual writer")
    options=writer_options(wire,packet)
    if options:return options
    if packet["history"] and packet["uses"].get("influence",{}).get("hard_gate_open"):
        return {"OPEN_COMPACT":contracts(wire)["COMPACT"]}
    return {}


def audit(private_donors=None):
    p=rel.static.PARENT
    f=READ(p/"private/FROZEN.json");d=READ(p/"private/SETTLED.json")
    require(d["freeze"]==sha(f),"Missing incumbent binding")
    service=f["service"];cards=f["cards"];base=keyed(d["rows"],cards)
    byunit=physical(p,d,"PacketWriter")
    paths={(u,a):byunit[du,da] for u,a,du,da,h in d["physical_origins"]["PacketWriter"]}
    jobs={}
    for u,c in cards.items():
        tr=d["traces"][u][DYNAMIC];packet=tr["writer_packet"];r=base[u,DYNAMIC];path=paths[u,DYNAMIC]
        w=READ(path.with_name("request.json"));reply=receipt(str(path),w,service)
        require(sha(w)==r["actor_request_sha256"] and reply["status"]==r["actor_status"] and
                (reply["answer"] is None or guarded_delivery(reply["answer"],tr["permission_packet"],c["sources"])==r["answer"]),
                "Original writer or delivery changed")
        for a,v in compile_options(w,packet).items():jobs[u,a]=v
    # Both UID (or an enrolled wire's logical digest) and exact body must match before a record is read.
    journals_used=[n for n in journals(ROOT/"b2_independent_admission_v1") if not any(term in n.lower() for term in
                   ("phase_check","phase-check","reserv","confirm","seal","shadow","heldout","held-out","holdout","b2_empty_native_delivery_v1"))]
    roots=set(cards)|{sha(w) for w in jobs.values()}
    refs=historical(jobs,roots,journals_used,service)
    rows={}
    for (u,a),name in refs.items():
        w=jobs[u,a];c=cards[u];tr=d["traces"][u][DYNAMIC];reply=receipt(name,w,service)
        r=rel.ext.SHARED["make_target"](c,a,reply,w,tr["writer_packet"],a)
        if reply["status"]=="OK":
            answer=guarded_delivery(reply["answer"],tr["permission_packet"],c["sources"])
            r.update(answer=answer,answer_sha256=sha(answer))
        rows[u,a]=r
    ctx=transfer_context(cards)
    cap=GradeCapture()
    with patch.object(rel.ext.TRANSFER,"context",ctx.__getitem__):grade_jobs(list(rows.values()),cards,cap)
    grade_wires={(u,(a,k)):w for (u,a,k),w in cap.jobs.items()}
    refs2=historical(grade_wires,roots|{sha(w) for w in grade_wires.values()},journals_used,service)
    replies={(u,a,k):receipt(refs2[u,(a,k)],w,service) if (u,(a,k)) in refs2 else
             {"status":"NO_EXACT_RECEIPT","answer":None,"request_sha256":sha(w)} for (u,a,k),w in cap.jobs.items()}
    with patch.object(rel.ext.TRANSFER,"context",ctx.__getitem__):grade_jobs(list(rows.values()),cards,GradeCapture(replies))
    inventory={"writers":[[u,a,sha(jobs[u,a]),p] for (u,a),p in sorted(refs.items())],
               "grades":[[u,a,k,sha(grade_wires[u,(a,k)]),p] for (u,(a,k)),p in sorted(refs2.items())]}
    if private_donors:
        with open(private_donors,"x",encoding="utf-8") as dst:
            os.chmod(private_donors,0o600)
            json.dump(inventory,dst,sort_keys=True)
    return cards,base,jobs,rows,refs,sha(inventory)


def outcomes(private_donors=None):
    cards,base,jobs,rows,refs,donor_sha=audit(private_donors)
    result={"calls":0,"physical_donor_map_sha256":donor_sha,"arms":{}}
    for a in ARMNAMES:
        result["arms"][a]={}
        for domain in DOMAINS:
            us=[u for u,method in jobs if method==a and cards[u]["domain"]==domain]
            out={"assigned":len(us),"groups":len({cards[u]["group"] for u in us}),
                 "distinct_wires":len({sha(jobs[u,a]) for u in us}),"writer_status":dict(Counter(
                         rows[u,a]["actor_status"] if (u,a) in rows else "NOT_FOUND" for u in us)),
                 "missing_distinct_writes":len({sha(jobs[u,a]) for u in us if (u,a) not in refs}),
                 "strata":dict(Counter(cards[u]["stratum"] for u in us)),"tracks":{}}
            complete=set(us)
            for t in TRACKS[domain]:
                pairs=[];lo=hi=0
                for u in us:
                    c=cards[u];x=native(c,base[u,DYNAMIC],t);y=native(c,rows[u,a],t) if (u,a) in rows else None
                    if x and y:pairs.append((u,x["primary"],y["primary"]))
                    else:complete.discard(u)
                    # Scores of all non-triggering assignments are exactly inherited, including failures.
                    if domain=="BenchPreS":continue
                    maximum=c["positions"] if domain=="RPEval" else 1
                    lo+=(y["primary"] if y else 0)-(x["primary"] if x else maximum)
                    hi+=(y["primary"] if y else maximum)-(x["primary"] if x else 0)
                delta=Counter()
                for u,x,y in pairs:delta[cards[u]["group"]]+=y-x
                out["tracks"][t]={"paired":len(pairs),"groups":len(delta),"positions_or_tasks":
                    sum(cards[u]["positions"] if domain=="RPEval" else 1 for u,x,y in pairs),
                    "base":sum(x for u,x,y in pairs),"candidate":sum(y for u,x,y in pairs),
                    "all_assigned_paired_bounds":[lo,hi] if domain!="BenchPreS" else None,
                    "leave_one_observed_group_out":[sum(delta.values())-max(delta.values()),sum(delta.values())-min(delta.values())] if delta else None}
            out["joint_complete"]=len(complete)
            result["arms"][a][domain]=out
    return result


if __name__=="__main__":
    sys.addaudithook(offline)
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--private-donors",help="Write a private recovery map to a new file outside the public repository.")
    args=parser.parse_args()
    if args.private_donors and Path(args.private_donors).resolve().is_relative_to(rel.REPO):
        parser.error("Choose a private path outside the repository")
    print(json.dumps(outcomes(args.private_donors),ensure_ascii=False,sort_keys=True,indent=2))
