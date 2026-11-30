"""Expand the matched RPEval generator comparison at fixed IPE-C activation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.contextual_match.rpr_appendix import render, templates


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
support = run_path(str(BASE/"scoped_choice_supply_v1/choice_supply.py"))
q = support["q"]
RUN = q.RUNS/HERE.name
PRIVATE = RUN/"private"
DETAIL, FIGURE = support["DETAIL"], support["FIGURE"]
ACTOR = "ContractActor"
ARMS = ("COMMON", "FIGURE17")
REFERENCES = ("RPR_PAPER_FULL","MEMADAPTER_FULL","DES2GEN_FULL")
WAVES = 3


def actor_pair(original, opened, prompt):
    payload = json.loads(original["messages"][-1]["content"])
    sources = payload["source_evidence"]
    policies = payload["preference_use_policy"]
    if (payload["current_context"] or payload["facts"]
            or [s["memory_id"] for s in sources] != [s["memory_id"] for s in policies]
            or any(s["policy"] not in {"A","B","C"} for s in policies)):
        raise ValueError("Inputs unsupported by unchanged Figure 17 contract")
    common = original if opened else dict(original, messages=[
        original["messages"][0], dict(role="user",content=json.dumps(
            dict(payload,source_evidence=[],preference_use_policy=[]),ensure_ascii=False))])
    text = render(prompt, {
        "QUESTION":payload["query"], "PERSONAS":json.dumps([s["text"] for s in sources] if opened else [],ensure_ascii=False),
        "INTENTS":"".join(s["policy"] for s in policies) if opened else "None",
    })
    figure = dict(original, messages=[dict(role="system",content="You are a helpful assistant"),
                                     dict(role="user",content=text)])
    if (common["model"],common["temperature"],common["max_tokens"]) != (
            figure["model"],figure["temperature"],figure["max_tokens"]):
        raise ValueError("Sampling contract changed")
    return dict(zip(ARMS,(common,figure),strict=True))


def prepare(asset):
    previous, refs, prior_wires, _ = q.links["prepare"](asset)
    formal = BASE/"rpeval_formal_multi_coverage_v1"
    formal_plan = q.read(formal/"PLAN.json")
    exposed = {r["uid"]:r for r in formal_plan["cases"] if r["independent_confirmation"] is False}
    endpoints = {r["uid"]:r for r in q.read(BASE/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"] if r["uid"] in exposed}
    originals = {(r["uid"],r["method"]):r for r in q.read(formal/"RESULT_ROWS.json")
                 if r["uid"] in endpoints and r["method"] in REFERENCES}
    prompt = templates()["Actor"]
    appendix = q.links["prior"]
    figure_template = appendix["template"](asset)
    original_groups = {r["group"] for r in refs.values()}
    source_rows = {}
    for uid,r in endpoints.items():
        full = originals.get((uid,"RPR_PAPER_FULL"))
        if not full or not all((s.get("grade") or {}).get("match") for s in r["scores"].values()):
            continue
        if full["actor_status"] != "OK" or q.sha(full["actor_request"]) != full["actor_request_sha256"]:
            raise ValueError("Original Actor wire drift")
        opened = r["old_route"]=="REUSE_RP"
        pair = actor_pair(full["actor_request"],opened,prompt)
        if uid in refs:
            suffix = "full" if opened else "empty"
            assert pair == {"COMMON":prior_wires[uid,"common_"+suffix],"FIGURE17":prior_wires[uid,"figure17_"+suffix]}
            continue
        labels = r["labels"]
        match = r["scores"]["IPE_C"]["grade"]["match"]
        old_detailed = {"IPE_C":match["matched"]}
        for m in REFERENCES:
            score = originals.get((uid,m),{}).get("native_fields") or {}
            value = score.get("match")
            old_detailed[m] = value["matched"] if value and value["positions"] == len(labels) else None
        source_rows[uid] = dict(stratum="C" if "C" in labels else "B" if "B" in labels else "A",
                                group=r["source_group"], history_open=opened, positions=len(labels),
                                old_detailed=old_detailed, wires=pair)
    if len(source_rows) != 178 or not {r["group"] for r in source_rows.values()} <= original_groups:
        raise ValueError("Coverage roster changed")
    if Counter(r["stratum"] for r in source_rows.values()) != {"A":73,"B":29,"C":76}:
        raise ValueError("Expected coverage strata changed")
    for stratum in "ABC":
        ids = sorted((u for u,r in source_rows.items() if r["stratum"]==stratum),
                     key=lambda u:q.sha([HERE.name,u]))
        for i,u in enumerate(ids):
            source_rows[u]["wave"] = i % WAVES + 1
    references = {}
    for uid,row in source_rows.items():
        case = exposed[uid]
        ref = q.read(q.ROOT/case["evaluation_path"])
        assert q.sha(json.dumps(ref,ensure_ascii=False,sort_keys=True).encode()) == case["evaluation_hash"]
        assert len(ref["intent_type"])==row["positions"]
        references[uid] = ref
    engine = q.links["engine"]

    def grade(uid, answer, track):
        detailed = engine.rpe_wire(formal_plan,exposed[uid],dict(uid=uid,answer=answer,actor_status="OK"))
        if track==DETAIL:
            return detailed
        text = appendix["plain_prompt"](figure_template,references[uid],answer)+"\n\n"+q.links["control"]["ADDENDUM"].format(
            positions=source_rows[uid]["positions"])
        return dict(detailed,messages=[dict(role="system",content="You are a helpful assistant"),
                                       dict(role="user",content=text)])

    identity = dict(service=previous["service_reference_sha256"],cards=source_rows,
                    grade=q.sha([grade(u,"<answer>",t) for u in source_rows for t in (DETAIL,FIGURE)]),
                    code={f.name:q.sha(f.read_bytes()) for f in (Path(__file__),HERE/"PROTOCOL.md",HERE/"run.sh",
                         BASE/"scoped_choice_supply_v1/choice_supply.py")})
    return identity,grade


def preflight(plan):
    actors = {q.sha(w):w for row in plan["cards"].values() for w in row["wires"].values()}
    archive, scans = support["archive"]["historical"](actors,plan["service"])
    succeeded = sum(any(r.get("status")=="OK" and r.get("answer") for r in rows) for rows in archive.values())
    return dict(tasks=len(plan["cards"]),groups=len({r["group"] for r in plan["cards"].values()}),
                denominations=Counter(r["stratum"] for r in plan["cards"].values()),
                allocations=Counter(r["wave"] for r in plan["cards"].values()), logical_actors=2*len(plan["cards"]),
                distinct_actors=len(actors),attempted_archive=len(archive),usable_archive=succeeded,
                archive_scans=scans, new_requests=0, plan_sha256=q.sha(plan))


def run_wave(plan, grade, wave, live):
    namespace = RUN/f"Wave{wave}"
    private = namespace/"private"
    if live:
        private.mkdir(mode=0o700,parents=True,exist_ok=True)
    call = support["stage"]
    call.__globals__.update(RUN=namespace,PRIVATE=private)
    cards = {uid:r for uid,r in plan["cards"].items() if r["wave"]==wave}
    wires = {(uid,m): r["wires"][m] for uid,r in cards.items() for m in ARMS}
    call.__globals__.update(DETAIL=ACTOR,FIGURE=FIGURE)
    replies = call(ACTOR,wires,plan["service"],live)
    call.__globals__.update(DETAIL=DETAIL,FIGURE=FIGURE)
    answers = {k:r["answer"] for k,r in replies.items() if r["status"]=="OK" and r.get("answer")}
    result = {k:{} for k in replies}
    for track in (DETAIL,FIGURE):
        wires = {k:grade(k[0],a,track) for k,a in answers.items()}
        for k,r in call(track,wires,plan["service"],live).items():
            score = q.links["score"](r,cards[k[0]]["positions"],track)
            fields = ("status","match","matched","positions","OPB","UPB","FM","severity")
            result[k][track] = {field:score[field] for field in fields if field in score}
    rows = [dict(uid=uid,**{k:r[k] for k in ("group","stratum","history_open","positions","old_detailed")},
              methods={m:dict(actor_status=replies[uid,m]["status"],
                              answer_sha256=q.sha(answers[uid,m]) if (uid,m) in answers else None,
                              scores=result[uid,m]) for m in ARMS}) for uid,r in cards.items()]
    ledger = [q.read(p) for p in namespace.glob("*/visible/*/record.json")]
    assert len(ledger) <= len(cards)*6
    report = dict(wave=wave,rows=rows,calls=len(ledger),stages=Counter(r["unit"]["stage"] for r in ledger),
                  transport=Counter(r["status"] for r in ledger),
                  reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                  unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                  retries=sum(r["automatic_retries"] for r in ledger))
    if live:
        q.probe.freeze(private/"SETTLED.json",dict(report=report,answers=[[u,m,a] for (u,m),a in answers.items()]))
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run","report"))
    cli.add_argument("appendix",type=Path)
    cli.add_argument("--wave",type=int,choices=range(1,WAVES+1))
    args = cli.parse_args()
    plan,grade = prepare(args.appendix.read_bytes())
    pin = PRIVATE/"PLAN.json"
    if args.action=="freeze":
        PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(pin,plan)
        forecast = preflight(plan)
        (HERE/"INVENTORY.json").write_text(json.dumps(forecast,sort_keys=True,indent=2)+"\n")
        print(json.dumps(forecast,sort_keys=True))
        return
    if args.wave is None or q.read(pin)!=plan:
        raise ValueError("Set --wave and restore the exact frozen plan")
    private = RUN/f"Wave{args.wave}"/"private"
    settlement = private/"SETTLED.json"
    if args.action=="run":
        with q.probe.runner_lock(RUN/"runner.lock"):
            if not settlement.exists():
                run_wave(plan,grade,args.wave,True)
    report = q.read(settlement)["report"]
    assert report == run_wave(plan,grade,args.wave,False)
    (HERE/f"WAVE{args.wave}.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
