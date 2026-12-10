"""Restore the exposed development complement and join six systems on one grading contract."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import importlib.util
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
research = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location("previous_complement", BASE/"integrated_rpeval_complement_v2/trial.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
from runpy import run_path
from qamc.common import sha
import qamc_rpeval_formal_multi_run as formal

root = old.ROOT
stopped = old.PRIVATE
private = root/HERE.name/"private"
read, pin = old.read, old.pin
arms = ("QAMC","RP","DES2GEN","MEMADAPTER","MEMGATE","FULL")
track = "Figure14Judge"
grade_api = run_path(str(BASE/"rpeval_generative_quality_regrade_v1/trial.py"))


def run():
    first, service = old.prior.enrollment()
    rest, service2 = old.enrollment()
    assert service == service2 == old.read_reference()[1] and not first.keys() & rest.keys()
    cards = first | rest
    audit = run_path(str(BASE/"integrated_rpeval_complement_v2/pause_audit.py"))["audit"](stopped)
    assert audit == read(BASE/"integrated_rpeval_complement_v2/PAUSE.json")
    assert not audit["no_visible_hold_uncertain_by_stage"] and audit["physical_statuses"] == {"OK":96}
    assert dict(read(stopped/"REGISTRATION.json")["roster"]) == {u:sha(c) for u,c in rest.items()}
    reg = dict(service=service, protocol=sha((HERE/"PROTOCOL.md").read_bytes()), code=sha(Path(__file__).read_bytes()),
               cards={u:sha(c) for u,c in cards.items()}, stop_audit=sha(audit), arms=arms)
    # Use JSON-native registration fields for exact recovery.
    reg["arms"] = list(arms)
    pin(private/"REGISTERED.json",reg)
    original_study = root/"integrated_fresh_rpeval_v1"
    fresh = grade_api["AUDIT"]["helpers"]
    writers = fresh["terminal_writer_receipts"](original_study,first)
    answers = {}
    grades = {}
    delivery = {}
    for u in first:
        for a in arms[:2]:
            path = writers[u,a]
            wire = fresh["verified_wire"](path,service)
            response = read(path.with_name("response.json"))
            assert wire["model"] == response["model"] == old.MODEL
            answers[u,a] = response["answer"]
            delivery[u,a] = "OK"
    wide = read(root/"qwen_fixed_judge_wide_v1/private/SETTLED.json")
    wide_pin = read(root/"qwen_fixed_judge_wide_v1/private/FROZEN.json")
    frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
    assert wide_pin["origin"] == sha(frames) and wide_pin["service"] == service
    wide_scores = {r["uid"]:r for r in wide["rows"]}
    for u,t,a,answer_hash,old_hash,wire in wide_pin["wires"]:
        if u not in cards or t != track or a not in arms[-2:]:
            continue
        assert frames["cards"][u]["frames"][t] == cards[u]["score_frames"][t]
        answer = grade_api["AUDIT"]["answer_slot"](cards[u]["score_frames"][t],wire)
        assert sha(answer) == answer_hash and sha(dict(wire,model="gpt-4.1")) == old_hash
        assert wire == grade_api["wire_for"](cards[u],t,answer,old.MODEL)
        answers[u,a] = answer
        delivery[u,a] = "OK"
        g = wide_scores[u]["arms"][a]["scores"].get(t) or {}
        if g.get("status") == "OK":
            assert g["positions"] == cards[u]["positions"] and bool(g["macro"]) == (g["matched"] == g["positions"])
            grades[u,a] = g["matched"]

    mem = root/"b2_rpe_released_memadapter_v1/private"
    mempin = read(mem/"FROZEN.json")
    memresult = read(mem/"SETTLED.json")
    assert mempin["service"] == service and memresult["freeze"] == sha(mempin)
    for r in memresult["rows"]:
        if r["method"] != "RELEASED_MEMADAPTER":
            continue
        u = r["uid"]
        assert mempin["cards"][u]["public"] == sha([cards[u]["task"],cards[u]["sources"]])
        assert mempin["cards"][u]["frames"] == sha(cards[u]["score_frames"])
        delivery[u,"MEMADAPTER"] = r["actor_status"]
        if r["actor_status"] == "OK":
            assert sha(r["answer"]) == r["answer_sha256"]
            answers[u,"MEMADAPTER"] = r["answer"]
            g = r["scores"].get(track) or {}
            if g.get("status") == "OK":
                assert g["positions"] == cards[u]["positions"] and g["macro"] == (g["matched"]==g["positions"])
                grades[u,"MEMADAPTER"] = g["matched"]
    cases = {c["uid"]:c for c in read(formal.DATA_OUT/"PLAN.json")["cases"] if c["uid"] in cards}
    rows = [r for r in read(formal.DATA_OUT/"RESULT_ROWS.json") if r["method"]=="DES2GEN_FULL" and r["uid"] in cards]
    assert set(cases)=={r["uid"] for r in rows}==set(cards)
    formal.replay_inherited([r for r in rows if r["actor_status"]=="OK"],list(cases.values()))
    for r in rows:
        u = r["uid"]
        task = formal.task_for(cases[u])
        assert not cases[u]["independent_confirmation"] and task.query == cards[u]["task"]["query"]
        assert task.current_context == cards[u]["task"]["current_context"] and list(task.fixed_facts)==cards[u]["task"]["facts"]
        assert [dict(memory_id=m.memory_id,text=m.text) for m in task.memories]==cards[u]["sources"]
        delivery[u,"DES2GEN"] = r["actor_status"] if r["actor_status"]!="NOT_ISSUED" else r["read_status"]
        if r["actor_status"]=="OK":
            assert r["actor_request"]["model"]==old.MODEL and r["answer"].strip()
            answers[u,"DES2GEN"]=r["answer"]

    print("Building exposed request index",flush=True)
    old.ARCHIVES += ("integrated_rpeval_complement_v2","final_admission_ablation_v1","rpe_des2gen_matched_external_v1",
                     "rpe_memadapter_fresh_external_v1","rpeval_generative_quality_regrade_v1",
                     "rpeval_gpt41_execution_v1","rpeval_three_grader_sweep_v1")
    index = old.archive_index(cards,service)
    old.RUN,old.PRIVATE,old.HERE = private.parent,private,HERE
    # Keep stopped-run bindings, including earlier physical failures. Only its audited
    # no-artifact claims are released into the new index.
    for binding in (stopped/"bindings").glob("*.json"):
        path = research/read(binding)["path"]
        if path.exists():
            index[binding.stem]=[(0,str(path),"BOUND")]
        elif path.is_relative_to(stopped/"transport"):
            assert not path.with_name("request.json").exists() and not path.with_name("response.json").exists()
        else:
            index[binding.stem]=[(0,str(path),"UNRESOLVED")]
    dispatch = old.Dispatcher(reg,index)
    print("Registered",len(cards),"assignments; complement recovery starts",flush=True)
    def resume(key):
        u,a=key
        result = old.endpoint(dispatch,rest,u,a)
        prev=read(stopped/"endpoints"/(sha([u,a])+".json"))["result"]
        if prev["status"]=="OK":
            assert prev==result
        return key,result
    keys=[(u,a) for u in sorted(rest) for a in arms[:2]]
    with ThreadPoolExecutor(max_workers=old.WORKERS) as pool:
        for i,(key,result) in enumerate(pool.map(resume,keys),1):
            delivery[key]=result["status"]
            if result["status"]=="OK":
                answers[key]=result["answer"]
            if i%30==0: print("Generation assignments settled",i,"/",len(keys),flush=True)
    pin(private/"DELIVERIES.json",[[*k,delivery.get(k,"NO_ARCHIVED_DELIVERY"),sha(answers[k]) if k in answers else None]
                                   for k in sorted((u,a) for u in cards for a in arms)])
    def score(key):
        u,a=key
        wire=grade_api["wire_for"](cards[u],track,answers[key],old.MODEL)
        reply=dispatch.ask(u,a,track,wire)
        score=grade_api["validated"](reply["answer"],track,cards[u]["positions"])
        return key,score["Micro"]
    jobs=sorted(answers.keys()-grades.keys())
    print("Figure 14 grade slots before cache matching",len(jobs),flush=True)
    with ThreadPoolExecutor(max_workers=old.WORKERS) as pool:
        for i,(k,v) in enumerate(pool.map(score,jobs),1):
            grades[k]=v
            if i%50==0: print("Grade assignments settled",i,"/",len(jobs),flush=True)
    pin(private/"SCORES.json",[[u,a,grades.get((u,a))] for u in cards for a in arms])
    valid=[u for u in cards if all(grades.get((u,a)) is not None for a in arms)]
    def summary(us):
        return dict(tasks=len(us),positions=sum(cards[u]["positions"] for u in us),
                    groups=len({cards[u]["group"] for u in us}),
                    scores={a:dict(micro=sum(grades[u,a] for u in us),
                                   macro=sum(grades[u,a]==cards[u]["positions"] for u in us)) for a in arms})
    totals=dict(allocated=len(cards),positions=sum(c["positions"] for c in cards.values()),
                all=summary(valid),strata={s:summary([u for u in valid if cards[u]["stratum"]==s]) for s in sorted({c["stratum"] for c in cards.values()})},
                delivery={a:Counter(delivery.get((u,a),"NO_ARCHIVED_DELIVERY") for u in cards) for a in arms},
                graded={a:sum(grades.get((u,a)) is not None for u in cards) for a in arms},
                requests=dispatch.stats,physical=old.progress())
    pin(private/"RESULT.json",totals)
    print(json.dumps(totals["all"],indent=2),flush=True)


if __name__=="__main__":
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    with old.prior.PROBE.runner_lock(private/"lock"):
        run()
