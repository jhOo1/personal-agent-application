"""Read-only verification of the complete phase delivery or score set. Emits anonymous coverage only."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def readonly(event,args):
    if event.startswith("socket.") or event in ("os.system","os.posix_spawn","os.remove","os.rename","os.mkdir"):
        raise RuntimeError("Offline endpoint verification cannot dispatch or mutate")
    if event=="open" and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
        raise RuntimeError("Offline endpoint verification cannot write")
    if event=="subprocess.Popen":
        argv=args[1]
        if not ((Path(args[0]).name=="rg" and "--files" in argv) or
                (Path(args[0]).name=="git" and len(argv)>4 and argv[1]=="-C" and argv[3]=="show")):
            raise RuntimeError("Unexpected process during endpoint verification")


def registered(rt):
    from phase_integrity import check, read, sha
    pin = read(rt.BASE/"PHASE_CHECK_PIN.json")
    rt.runtime_check(pin,rt.BASE)
    panel = read(rt.RUNS/"unified_development_panel_v1/private/FROZEN.json")
    layout = rt.roster_check(pin,panel)
    reg = read(rt.PRIVATE/"registration.json")
    check(reg == dict(protocol=sha((rt.BASE/"PHASE_CHECK_PROTOCOL.md").read_bytes()),candidate=pin,
            service=panel["service"],allocation=layout,methods=rt.METHODS,draw=1,
            authorization="user_direct_2026-12-03_phase44_only",workers=20,spacing=rt.SPACING),
          "Current phase registration differs from the original protocol, runtime or roster")
    return {u:c for u,c in panel["cards"].items() if c["partition"]=="phase_check"}, reg


def local_path(rt,reg,uid,stage,wire):
    from phase_integrity import sha
    protocol={"study":rt.HERE.name,"registration":sha(reg),"model":wire["model"],"concurrency":1,
              "spacing_seconds":rt.SPACING,"automatic_retries":0,
              "stages":{stage:{k:wire[k] for k in ("temperature","max_tokens")}}}
    unit={"protocol_sha256":sha(protocol),"root_id":uid,"method":"SHARED/"+sha(wire),"stage":stage,"replicate":1}
    return rt.PRIVATE/"transport"/"visible"/sha(unit)/"record.json"


def run(action):
    from phase_integrity import check, exact_file_set, read, sha, verify_delivery, verify_score
    import phase_run as rt
    from opponent_archive import first_receipt
    from opponents import generate as opponent
    cards,reg=registered(rt)
    jobs=[(u,m) for u,c in cards.items() for m in rt.METHODS[c["domain"]]]
    deliveries=rt.PRIVATE/"deliveries"
    scores=rt.PRIVATE/"scores"
    exact_file_set(deliveries,jobs)
    if action=="scores":
        exact_file_set(scores,jobs)
        import extension_trial
        import analysis
        from closure_audit import transfer_context
        from summarize_phase import labels_from_context
        context=transfer_context(cards)
        enriched=labels_from_context(cards,context,extension_trial)
    index=rt.index_archive(cards,reg["service"])

    def first(uid,stage,wire):
        return index.lookup(uid,stage,wire) or local_path(rt,reg,uid,stage,wire)

    checks=defaultdict(Counter)
    pins={}
    common=defaultdict(dict)
    for u,m in jobs:
        c=cards[u]
        public={k:c[k] for k in ("uid","domain","task","sources")}
        path=deliveries/(sha([u,m])+".json")
        data=read(path)
        pins[path]=sha(data)
        external=m not in (rt.CANDIDATE,rt.PARENT,rt.STATIC)
        def generate(ask):
            if m==rt.CANDIDATE:
                return rt.candidate(public["task"],public["sources"],ask)
            if not external:
                return rt.generate_control(public["task"],public["sources"],ask,m)
            return opponent(public,m,ask)
        def donor(stage,wire):
            return first_receipt(public,m,stage,wire,reg["service"])
        args=reg,rt.REPO,rt.PRIVATE,rt.archive_role
        verify_delivery(data,public,m,*args,generate,preferred=donor if external else None,expected_first=first)
        counts=checks[c["domain"],m]
        counts["assigned"]+=1
        counts["verified_deliveries"]+=1
        counts["usable_deliveries"]+=data["status"]=="OK"
        counts["delivery_failure_or_missing"]+=data["status"]!="OK"
        counts["bound_generation_stages"]+=len(data["bindings"])
        if action=="scores":
            def grade(delivered,ask):
                def native(uid,arm,stage,field,wire):
                    check((uid,arm)==(u,m),"Unexpected native grading assignment")
                    return ask("grade/"+stage+"/"+field,wire)
                return rt.score_deliveries({(u,m):delivered},{u:c},context,native,extension_trial)[u,m]
            path=scores/path.name
            saved=read(path)
            pins[path]=sha(saved)
            verify_score(saved,data,*args,grade,expected_first=first)
            counts["verified_scores"]+=1
            counts["bound_grade_fields"]+=len(saved["bindings"])
            valid=True
            for slot in analysis.slots(enriched[u]):
                if slot.required:
                    ok=analysis.score_value(enriched[u],saved["row"],slot) is not None
                    counts["allocated/"+slot.metric]+=slot.weight
                    counts["scorable/"+slot.metric]+=slot.weight*ok
                    valid=valid and ok
            common[u][m]=valid
    exact_file_set(deliveries,jobs)
    if action=="scores":
        exact_file_set(scores,jobs)
    check(all(sha(read(p))==d for p,d in pins.items()),"Saved endpoints changed during verification")
    summary={"mode":action,"assignments":len(jobs),"verified_deliveries":len(jobs),
             "verified_scores":len(jobs) if action=="scores" else 0,"new_calls":0,
             "by_benchmark_method":{d:{m:dict(checks[d,m]) for m in methods} for d,methods in rt.METHODS.items()}}
    if action=="scores":
        summary["all_methods_all_required_fields_scorable_tasks"]={d:sum(
            all(common[u][m] for m in methods) for u,c in cards.items() if c["domain"]==d)
            for d,methods in rt.METHODS.items()}
    return summary


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("deliveries","scores"))
    args=cli.parse_args()
    if not os.getenv("QAMC_ENDPOINT_VERIFY_ENV"):
        launcher=(HERE/"run.sh").read_text()
        marker='script="$1/phase_run.py"'
        if launcher.count(marker)!=1:
            raise RuntimeError("Phase bootstrap changed")
        os.environ["QAMC_ENDPOINT_VERIFY_ENV"]="1"
        os.execvp("bash",["bash","-c",launcher.replace(marker,'script="$1/verify_endpoints.py"'),
                           str(HERE/"run.sh"),args.mode])
    sys.addaudithook(readonly)
    print(json.dumps(run(args.mode),ensure_ascii=False,indent=2,sort_keys=True))
