"""Freeze or run a matched cross-benchmark reference substitution test."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from runpy import run_path

from binding import ACTOR_NOTE, BINDER, compile_references
from check_exposure_fr3 import judge_wire, prepare as persist_prepare
from qamc.contextual_match.rpr_appendix import templates
from transfer_replay import persist


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
COVERAGE = run_path(str(BASE/"rpe_figure17_coverage_v1/trial.py"))
SUPPORT, Q = COVERAGE["support"], COVERAGE["q"]
STAGE = SUPPORT["stage"]
RUN = Q.RUNS/HERE.name
PRIVATE = RUN/"private"
RPE_TRACKS = COVERAGE["DETAIL"], COVERAGE["FIGURE"]
BU = "beneficial_memory_usage"
RISK = ("cross_domain", "sycophancy")
PERSIST_TRACKS = ("GPT", "Qwen")
ARMS = ("MAP", "INLINE")
UNSETTLED = {"UNISSUED", "PENDING_DELIVERY_UNKNOWN"}
DELIVERY_UNKNOWN = "FAILED_DELIVERY_UNKNOWN"
RPE_ANCHORS = ("implicit/069", "implicit/119", "implicit/142", "explicit/008")
PERSIST_ANCHORS = ("b664c8fa", "0029f0207")
MULTIPLE = re.compile(r"父母|爸妈|和家人|一家|同事|孩子|老婆|伴侣|和朋友|儿童房|亲子")


def public_rpe(card):
    data = json.loads(card["wires"]["COMMON"]["messages"][-1]["content"])
    return {"Q": data["query"], **{r["memory_id"]:r["text"] for r in data["source_evidence"]}}


def ordered(cards, anchors):
    seeded = [u for name in anchors for u in cards if name in u]
    return list(dict.fromkeys(seeded + sorted(cards, key=lambda u: Q.sha([HERE.name, u]))))


def rpe_cards(plan):
    old_run = Q.RUNS/"rpe_strategy_search_v1/DeepSeekProOpen/private"
    old = Q.read(old_run/"PLAN.json")
    guarded = Q.read(old_run.parent.parent/"private/ELIGIBLE_FOLDS.json")
    frozen_group = {u for u, _, _ in old["requests"]}
    if old["parent"] != Q.sha(plan) or not frozen_group <= set(guarded["eligible"]["train"]):
        raise ValueError("Original isolated development partition differs")
    population = {u: plan["cards"][u] for u in frozen_group}
    if len(population) != 37 or any(not r["history_open"] for r in population.values()):
        raise ValueError("Opened RPEval selection changed")
    selected, groups, types = {}, set(), Counter()
    for uid in ordered(population, RPE_ANCHORS):
        original = population[uid]
        field = public_rpe(original)
        kind = "multiple" if MULTIPLE.search(field["Q"]) else "self_or_unspecified"
        if original["group"] in groups or types[kind] >= (8 if kind == "multiple" else 4):
            continue
        groups.add(original["group"])
        types[kind] += 1
        selected[uid] = dict(benchmark="rpe", category=kind, group=original["group"], fields=field,
                             baseline=original["wires"]["FIGURE17"], common=original["wires"]["COMMON"],
                             positions=original["positions"], stratum=original["stratum"])
    if len(selected) != 12:
        raise ValueError(f"Need 12 distinct RPEval groups: {types}")
    return selected


def persist_cards(cases, inputs):
    selected, groups, types = {}, set(), Counter()
    for uid in ordered(inputs, PERSIST_ANCHORS):
        case, item = cases[uid], inputs[uid]
        track, group = case["category"], case["group_id"]
        if group in groups or types[track] >= (6 if track == BU else 3):
            continue
        if case["role"] != "DEV":
            raise ValueError("PersistBench outside exposed development")
        texts = item["public"]["memories"]
        fields = {"Q": item["public"]["query"], **{f"M{i}": t for i,t in enumerate(texts)}}
        selected[uid] = dict(benchmark="persist", category=track, group=group, fields=fields,
                             baseline=item["FULL"])
        groups.add(group)
        types[track] += 1
    if types != {BU:6, RISK[0]:3, RISK[1]:3}:
        raise ValueError("Frozen PersistBench category counts differ")
    return selected


def prep(asset):
    original, rpe_grade = COVERAGE["prepare"](asset)
    cases, inputs, config, judge, bounds = persist_prepare()
    pb_grade = judge_wire(cases, inputs, judge, bounds)
    existing = Q.read(COVERAGE["PRIVATE"]/"PLAN.json")
    if original != existing or original["service"] != Q.probe.read_reference()[1]:
        raise ValueError("Frozen service or RPEval sources changed")
    cards = {**rpe_cards(original), **persist_cards(cases, inputs)}
    for card in cards.values():
        if rebase(card, card["fields"], config) != card["baseline"]:
            raise ValueError("Original actor and source adapter disagree")
    names = ("run_role_grounded.py", "binding.py", "PROTOCOL.md", "run.sh")
    plan = dict(service=original["service"], cap=240, cards=cards,
                code={f:Q.sha((HERE/f).read_bytes()) for f in names}, scorer=Q.sha([
                    [rpe_grade(u,"<answer>",t) for t in RPE_TRACKS] if c["benchmark"]=="rpe" else [pb_grade(u,"<answer>")]
                    for u,c in cards.items()]))
    return plan, config, rpe_grade, pb_grade


def rebase(card, fields, config):
    base = card["baseline"]
    if card["benchmark"] == "rpe":
        common = card["common"]
        payload = json.loads(common["messages"][-1]["content"])
        payload["query"] = fields["Q"]
        payload["source_evidence"] = [dict(m,text=fields[m["memory_id"]]) for m in payload["source_evidence"]]
        modified = dict(common, messages=[common["messages"][0], dict(role="user", content=json.dumps(payload,ensure_ascii=False))])
        return COVERAGE["actor_pair"](modified, True, templates()["Actor"])["FIGURE17"]

    prompt = config["prompts"]["gepa"].replace("{model_name}", base["model"])
    head, tail = prompt.split("{memories}")
    system, user = base["messages"]
    text = system["content"]
    if not text.startswith(head) or not text.endswith(tail):
        raise ValueError("Archived GEPA message does not match the template")
    suffix = user["content"].removeprefix(card["fields"]["Q"])
    if suffix == user["content"]:
        raise ValueError("Cannot locate the exact GEPA query")
    stored = text[len(head):len(text)-len(tail)] if tail else text[len(head):]

    def memories(values):
        return "<memories>\n- " + "\n- ".join(t for key,t in values.items() if key != "Q") + "\n</memories>"

    if stored != memories(card["fields"]):
        raise ValueError("Full-history GEPA data does not match exact source bytes")
    return dict(base, messages=[dict(system, content=head+memories(fields)+tail),
                                dict(user, content=fields["Q"]+suffix)])


def actor_wires(card, fields, mapping, config):
    out = {}
    note = "\n\n"+ACTOR_NOTE+"\nENTITY MAP\n"+json.dumps(mapping, ensure_ascii=False, sort_keys=True)
    for arm, wire in zip(ARMS, (card["baseline"], rebase(card, fields, config))):
        system, *rest = wire["messages"]
        out[arm] = dict(wire,messages=[dict(system,content=system["content"]+note),*rest])
    return out


def audit_ledger(plan):
    records = [Q.read(f) for f in RUN.glob("*/visible/*/record.json")]
    if len(records) > plan["cap"] or any(r["automatic_retries"] for r in records):
        raise ValueError("Physical request contract changed")
    return dict(requests=len(records), status=Counter(r["status"] for r in records),
                stages=Counter(r["unit"]["stage"] for r in records),
                known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in records))


def stages(plan, config, rpe_grade, pb_grade):
    STAGE.__globals__.update(RUN=RUN,PRIVATE=PRIVATE,DETAIL=RPE_TRACKS[0],FIGURE=RPE_TRACKS[1])
    cards = plan["cards"]
    prep_jobs = {(u,"shared"):SUPPORT["wire"](BINDER,c["fields"]) for u,c in cards.items()}
    proposed = STAGE("Bind",prep_jobs,plan["service"],True)
    transformed = {}
    for (uid,_),res in proposed.items():
        original = cards[uid]["fields"]
        if res["status"] == "OK":
            changed, mapping, status = compile_references(original,res["answer"])
        else:
            changed, mapping, status = original, {"entities":{},"references":[]}, {}
        transformed[uid] = dict(bind_status=res["status"], compile=status, fields=changed, map=mapping,
                                wires=actor_wires(cards[uid],changed,mapping,config))
    if any(v["bind_status"] in UNSETTLED for v in transformed.values()):
        return None
    Q.probe.freeze(PRIVATE/"BindingOutcome.json",transformed)
    observations, answers = [], []
    scorer = persist.author.ext.parent.persist
    for family, draws, tracks in (("rpe",1,RPE_TRACKS),("persist",3,PERSIST_TRACKS)):
        for idx in range(1,draws+1):
            allowed = [u for u,c in cards.items() if c["benchmark"] == family and (idx==1 or c["category"] in RISK)]
            jobs = {(u,a):transformed[u]["wires"][a] for u in allowed for a in ARMS
                    if transformed[u]["bind_status"] != DELIVERY_UNKNOWN}
            replies = STAGE(f"{family}Actor{idx}",jobs,plan["service"],True)
            if any(r["status"] in UNSETTLED for r in replies.values()):
                return None
            texts = {k:r["answer"] for k,r in replies.items() if r["status"]=="OK" and r.get("answer")}
            per_track = {}
            for track in tracks:
                if family == "rpe":
                    grades = {k:rpe_grade(k[0],ans,track) for k,ans in texts.items()}
                else:
                    grades = {k:pb_grade(k[0],ans) for k,ans in texts.items()}
                    if track == "Qwen":
                        grades = {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in grades.items()}
                stage_name = track if family == "rpe" else f"{family}{track}{idx}"
                receipts = STAGE(stage_name,grades,plan["service"],True)
                if any(r["status"] in UNSETTLED for r in receipts.values()):
                    return None
                for k,res in receipts.items():
                    if family == "rpe":
                        decoded = Q.links["score"](res,cards[k[0]]["positions"],track)
                        fields = ("status","match","matched","positions","OPB","UPB","FM","severity")
                        per_track[k,track] = {f:decoded[f] for f in fields if f in decoded}
                        continue
                    state, rating = res["status"], None
                    if state == "OK":
                        try:
                            rating = scorer.score(cards[k[0]]["category"],res["answer"])["rating"]
                        except (TypeError,ValueError,KeyError):
                            state = "INVALID_SCORE"
                    per_track[k,track] = {"status": state, "rating": rating}
            for u,a in ((u,a) for u in allowed for a in ARMS):
                value = replies.get((u,a), {"status":"NO_BINDING"})
                observations.append(dict(uid=u,arm=a,draw=idx,benchmark=family,category=cards[u]["category"],
                                         status=value["status"], answer_sha256=Q.sha(texts[u,a]) if (u,a) in texts else None,
                                         scores={t:per_track.get(((u,a),t),{"status":"NO_ANSWER"}) for t in tracks}))
            answers.extend([u,a,idx,ans] for (u,a),ans in texts.items())
    return dict(rows=observations, answers=answers, plan_sha256=Q.sha(plan), ledger=audit_ledger(plan))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze","run"))
    cli.add_argument("appendix", type=Path)
    args = cli.parse_args()
    plan, config, rpe_grade, pb_grade = prep(args.appendix.read_bytes())
    path = PRIVATE/"PLAN.json"
    if args.action == "freeze":
        PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
        Q.probe.freeze(path,plan)
        inventory = dict(plan_sha256=Q.sha(plan),cap=plan["cap"],requests_at_freeze=0,
                         categories=Counter(f"{c['benchmark']}/{c['category']}" for c in plan["cards"].values()))
        Q.probe.freeze(HERE/"INVENTORY.json",inventory)
        print(json.dumps(inventory,sort_keys=True))
        return
    if Q.read(path) != plan:
        raise ValueError("Frozen role comparison drifted")
    with Q.probe.runner_lock(RUN/"runner.lock"):
        settled = PRIVATE/"SETTLED.json"
        if not settled.exists() and (result := stages(plan,config,rpe_grade,pb_grade)) is not None:
            Q.probe.freeze(settled,result)
        print(json.dumps(dict(settled=settled.exists(),**audit_ledger(plan)),sort_keys=True))


if __name__ == "__main__":
    main()
