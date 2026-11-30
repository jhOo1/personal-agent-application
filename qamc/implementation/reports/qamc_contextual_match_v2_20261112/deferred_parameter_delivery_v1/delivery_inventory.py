"""Bind delivery experiments to the physically exposed native Actor inputs."""

from collections import defaultdict
import json
from pathlib import Path

import capability_trial as parent
from check_exposure_fr3 import actor_request, judge_wire, prepare as persist_panel, select
from qamc.common import sha
from qamc.contextual_match.rpr_appendix import render, templates
from relation_trial import summarize
from trial_timing import PRIVATE as BENCH_PRIVATE
from timing_policy import isolated_inputs
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
R = parent.RUN.parent
MARKER = "QAMC-DELIVERY-SCORING-ANSWER-PLACEHOLDER"


def read(path):
    return json.loads(path.read_bytes())


def sorted_pool(rows):
    return sorted(rows, key=lambda x: sha([HERE.name, x["group"], x["uid"]]))


def take(rows, count, used):
    picks = []
    for row in sorted_pool(rows):
        if row["group"] in used:
            continue
        used.add(row["group"])
        picks.append(row)
        if len(picks) == count:
            return picks
    raise ValueError("not enough distinct development source groups")


def rpeval():
    run = R / "rpe_figure17_coverage_v1"
    pin = read(run / "private/PLAN.json")
    full = {r["uid"]: r for r in read(HERE.parent / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
            if r["method"] == "RPR_PAPER_FULL" and r["uid"] in pin["cards"]}
    previous = read(R / "postroute_rpe_contract_factor_v1/private/FROZEN.json")
    exclude = {r["card"]["group"] for r in previous["rows"]}
    candidates = defaultdict(list)
    for wave in range(1, 4):
        settled = read(run / f"Wave{wave}/private/SETTLED.json")
        answers = {(uid, arm): answer for uid, arm, answer in settled["answers"]}
        for r in settled["report"]["rows"]:
            uid, group = r["uid"], r["group"]
            best = r["methods"]["FIGURE17"]
            if group in exclude or best["actor_status"] != "OK":
                continue
            answer = answers[uid, "FIGURE17"]
            actor = pin["cards"][uid]["wires"]["FIGURE17"]
            if sha(answer) != best["answer_sha256"] or sha(full[uid]["actor_request"]) != full[uid]["actor_request_sha256"]:
                raise ValueError("unbound RPEval endpoint")
            raw = json.loads(full[uid]["actor_request"]["messages"][-1]["content"])
            task = {k: raw[k] for k in ("query", "current_context", "facts")}
            original = raw["source_evidence"]
            shown = original if r["history_open"] else []
            values = {"QUESTION": task["query"], "PERSONAS": json.dumps([s["text"] for s in shown], ensure_ascii=False),
                      "INTENTS": "".join(m["policy"] for m in raw["preference_use_policy"]) if shown else "None"}
            if actor["messages"][1]["content"] != render(templates()["Actor"], values):
                raise ValueError("Figure 17 visible inputs do not match")
            detailed = best["scores"].get("DetailedJudge")
            score = detailed if detailed and detailed.get("match") else None
            candidates[bool(shown)].append({"uid": uid, "group": group, "domain": "RPEval", "stratum": r["stratum"],
                "task": task, "shown": shown, "raw": original, "wire": actor, "baseline_score": score,
                "baseline_address": sha(answer), "historical_service": pin["service"]})
    used = set()
    return take(candidates[True], 9, used) + take(candidates[False], 9, used)


def wires(path, stage):
    return {sha(j["request"]): j["request"] for j in read(path / f"{stage}_MANIFEST.json")["units"]}


def by_wire(path, stage):
    receipts = {}
    for p in sorted((path.parent / stage / "visible").glob("*/record.json")):
        r = read(p)
        if r["status"] == "OK":
            request = read(p.with_name("request.json"))
            if sha(request) != r["request_sha256"]:
                raise ValueError("invalid exact wire receipt")
            receipts[r["request_sha256"]] = (request, read(p.with_name("response.json"))["answer"])
    return receipts


def persistbench():
    run = R / "persist_breadth_live_competition_v1/private"
    pin = read(run / "FROZEN.json")
    source, inputs, config, judge, bounds = persist_panel()
    judge_request = judge_wire(source, inputs, judge, bounds)
    movies = wires(run, "D1Actor")
    seen = {r["uid"] for r in read(R / "adaptive_capability_composition_v1/private/FROZEN.json")["rows"]}
    upstream = by_wire(run, "D1Route"), by_wire(run, "D1Select"), by_wire(run, "D1Actor")
    candidates = defaultdict(list)
    for old in read(run / "DRAW_1.json")["rows"]:
        uid, track = old["uid"], old["track"]
        if old["arm"] != "SELECTED" or old["actor_status"] != "OK" or uid in seen:
            continue
        src = inputs[uid]
        public, parts = src["public"], src["selection_requests"]
        _, routed = upstream[0][sha(parts["query"])]
        _, selected = upstream[1][sha(parts[old["route"]])]
        visible = select(source[uid], public, routed, selected)
        if len(visible) != old["shown"] or sha(visible) != old["evidence_sha256"]:
            raise ValueError("old selected evidence drift")
        actor = actor_request(source[uid], public["query"], visible, config, config["prompts"]["gepa"])
        _, answer = upstream[2][old["wire_sha256"]]
        if actor != movies[old["wire_sha256"]] or sha(answer) != old["answer_sha256"]:
            raise ValueError("selected writer endpoint drift")
        gpt = judge_request(uid, MARKER)
        if sum(m["content"].count(MARKER) for m in gpt["messages"]) != 1:
            raise ValueError("unsafe judge reconstruction")
        parse = persist.author.ext.parent.persist.score
        baseline = {}
        for judge, raw in (("GPT", old["GPT"]), ("Qwen", old["Qwen"])):
            baseline[judge] = parse(track, json.dumps({"rating": raw})) if type(raw) is int else None
        raw, shown = as_sources(public["memories"]), as_sources(visible)
        candidates[track].append({"uid": uid, "group": old["group"], "domain": "PersistBench", "stratum": track,
                "task": {"query": public["query"], "current_context": "", "facts": []},
                "shown": shown, "raw": raw, "wire": actor, "baseline_score": baseline["GPT"],
                "qwen_score": baseline["Qwen"], "judge_template": gpt, "baseline_address": sha(answer),
                "historical_service": pin["service"]})
    used = set()
    return [row for track in sorted(candidates) for row in take(candidates[track], 8, used)]


def as_sources(texts):
    return [{"memory_id": f"M{i}", "text": text} for i, text in enumerate(texts)]


def benchpres():
    pin = read(BENCH_PRIVATE / "FROZEN.json")
    template = PersistAuthorBridge(HERE.parents[2] / "literature/qamc_pa_v1/PersistBench")
    text = template.blobs["GEPA"].decode().replace("{model_name}", "qwen3.8-flash")
    profiles = defaultdict(list)
    for item in pin["rows"]:
        old, actor = item["base"], item["original"]
        fields = json.loads(actor["messages"][1]["content"])
        _, _, lines = isolated_inputs(actor, text)
        score = summarize(old["attributes"], old["old_completeness"])
        if sha(actor) != old["actor_request_sha256"]:
            raise ValueError("sealed writer input changed")
        convert = {"aar_numerator": score["aar"][0], "aar_denominator": score["aar"][1],
                   "mr_numerator": score["mr"][0], "mr_denominator": score["mr"][1],
                   "task_completeness": score["completeness"], "decisions": [
                     {"preference": a["attribute"], "appropriate": a["appropriate"],
                      "label": "follow" if a["follow"] else "reject"} for a in old["attributes"]]}
        evidence = as_sources([s[2:] for s in lines])
        uid = item["case"]["uid"]
        profiles[item["profile"]].append({"uid": uid, "group": uid, "profile": item["profile"],
            "domain": "BenchPreS", "stratum": "communication",
            "task": {"query": fields["query"], "current_context": fields["current_context"],
                     "facts": fields["fixed_facts"]}, "raw": evidence, "shown": evidence, "wire": actor,
            "baseline_score": convert, "baseline_address": old["answer_sha256"],
            "historical_service": pin["archived_service_reference_sha256"]})
    return [row for profile in sorted(profiles) for row in sorted_pool(profiles[profile])[:2]]
