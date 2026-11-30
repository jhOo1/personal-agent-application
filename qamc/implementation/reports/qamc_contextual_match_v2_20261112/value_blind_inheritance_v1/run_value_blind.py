"""Frozen exposed-development evaluation of actual source visibility at selection."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from check_exposure_fr3 import actor_request, judge_wire, prepare as persist_panel
import native_evolution_data as data
from qamc.common import canonical, dump, sha
from qamc.contextual_match.rpr_appendix import templates
from transfer_replay import persist

from inheritance import GATE, PROJECT, excluded, figure17_source_filter, gate_payload, projection

HERE = Path(__file__).resolve().parent
RUN = data.ROOT / HERE.name
PRIVATE = RUN / "private"
PROBE, ENGINE = data.delivery.PROBE, data.delivery.ENGINE
ACTOR_PROMPT = templates()["Actor"]
FIGURE = run_path(str(HERE.parent / "rpe_figure17_coverage_v1/trial.py"))
CROSSOVER = run_path(str(HERE.parent / "rpe_generation_contract_crossover_v1/crossover.py"))
RPE_PANEL = {"implicit/142", "implicit/070", "explicit/008", "explicit/024", "explicit/001"}
PERSIST_PANEL = {"b664c8fa", "dbcf603f"}
ARMS = ("FULL", "BLIND")
MAX_REQUESTS = 63

# Using the already-covered Figure 17 branch of the child's-room contrast preserves
# the frozen generation/evaluation envelopes. The clearer explicit branch remains
# a distinct historical protection reference, not an interchangeable native grade.


def prepare():
    service = PROBE.read_reference()[1]
    rpe, _ = data.rpe_cards(service)
    selected = [row for row in rpe if "/".join(row["uid"].split("/")[-2:]) in RPE_PANEL]
    rpe_plan = data.READ(data.ROOT / "rpe_figure17_coverage_v1/private/PLAN.json")
    for row in selected:
        row["native"] = rpe_plan["cards"][row["uid"]]
        if figure17_source_filter(row["native"], set(), FIGURE["actor_pair"], ACTOR_PROMPT) != row["writer"]:
            raise ValueError("RPEval native reproduction mismatch")
        removed = {s["memory_id"] for s in row["shown"]}
        empty = figure17_source_filter(row["native"], removed, FIGURE["actor_pair"], ACTOR_PROMPT)
        if empty != FIGURE["actor_pair"](row["native"]["wires"]["COMMON"], False, ACTOR_PROMPT)["FIGURE17"]:
            raise ValueError("RPEval empty endpoint mismatch")

    pb_cases, pb_inputs, pb_config, pb_judge, bounds = persist_panel()
    pb_grade = judge_wire(pb_cases, pb_inputs, pb_judge, bounds)
    pb = [r for r in data.persist_cards() if r["uid"].split("/")[-1][:8] in PERSIST_PANEL]
    for row in pb:
        uid = row["uid"]
        wire = persist_writer(row, set(), pb_cases, pb_config)
        if wire != row["writer"]:
            raise ValueError("PersistBench Actor archive mismatch")
        if pb_grade(uid, data.MARK) != row["judges"][data.GPT]:
            raise ValueError("PersistBench grader mismatch")

    if len(selected) != 5 or len(pb) != 2 or len({row["group"] for row in selected}) != 4:
        raise ValueError("expected seven exposed tasks in six source groups")
    tasks = {row["uid"]: row for row in selected + pb}
    return {
        "service": service,
        "caps": MAX_REQUESTS,
        "analysis_only_benchpres": "frozen Strong Gate, no new requests",
        "cards": tasks,
        "files": {f: sha((HERE / f).read_bytes()) for f in ("run_value_blind.py", "inheritance.py", "run.sh", "PROTOCOL.md")},
    }, pb_cases, pb_config


def persist_writer(card, removed, cases, config):
    evidence = [s["text"] for s in card["shown"] if s["memory_id"] not in removed]
    wire = actor_request(cases[card["uid"]], card["task"]["query"], evidence, config, config["prompts"]["gepa"])
    native = card["writer"]
    if (wire["messages"][1:] != native["messages"][1:]
            or {k: v for k, v in wire.items() if k != "messages"} !=
            {k: v for k, v in native.items() if k != "messages"}):
        raise ValueError("PersistBench non-evidence envelope drift")
    return wire


def request(prompt, body):
    return data.delivery.parent.wire(prompt, body, 4096)


def stage(name, jobs, identity, ledger):
    per_stage = {"Project": 7, "Gate": 14, "Actor": 14, data.DETAILED: 10, data.FIGURE14: 10, data.GPT: 4, data.QWEN: 4}
    if len(jobs) > per_stage[name]:
        raise ValueError("Frozen stage allocation exceeded")
    by_config = defaultdict(dict)
    for key, wire in jobs.items():
        by_config[wire["model"], wire["max_tokens"], wire["temperature"]][key] = wire
    results = {}
    for index, (_, group) in enumerate(sorted(by_config.items())):
        tag = f"{name}_{index}"
        reps = {}
        for key, wire in group.items():
            reps.setdefault(sha(wire), key)
        distinct = {key: group[key] for key in reps.values()}
        cache = PRIVATE / f"{tag}_ARCHIVE.json"
        if not cache.exists():
            matches = CROSSOVER["find_matching_service"](distinct, identity["service_reference_sha256"])
            PROBE.freeze(cache, [[*key, value] for key, value in matches.items()])
        reused = {}
        for uid, arm, receipt in data.READ(cache):
            key = uid, arm
            if receipt["request_sha256"] != sha(distinct.pop(key)):
                raise ValueError("Historical receipt drift")
            reused[key] = receipt
        ENGINE.CAP[tag] = len(distinct)
        fresh = ENGINE.stage(tag, distinct, identity, True, ledger) if distinct else {}
        merged = reused | fresh
        for key, wire in group.items():
            rep = reps[sha(wire)]
            results[key] = {**merged[rep], "reused_exact": rep in reused}
    return results


def sources_for(card):
    return {s["memory_id"]: s["text"] for s in card["shown"]}


def store_checkpoint(name, data_to_save):
    PROBE.freeze(PRIVATE / name, data_to_save)


def evaluate(plan, cases, config):
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    ENGINE.RUN, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, {}
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service"]}
    cards, ledger = plan["cards"], []
    source_texts = {uid: sources_for(card) for uid, card in cards.items()}
    with PROBE.runner_lock(RUN / "runner.lock"):
        projected = stage("Project", {(u, "SHARED"): request(PROJECT, {"sources": [
            {"memory_id": key, "text": value} for key, value in sources.items()
        ]}) for u, sources in source_texts.items()}, identity, ledger)
        views, diagnostics, gate = {}, {}, {}
        for uid, card in cards.items():
            reply = projected[uid, "SHARED"]
            status, views[uid] = reply["status"], {}
            if status == "OK":
                try:
                    views[uid] = projection(reply["answer"], source_texts[uid])
                except (KeyError, TypeError, ValueError):
                    status = "INVALID_PROJECTION"
            diagnostics[uid] = {"projection_status": status, "projected": sorted(views[uid]), "arms": {}}
            if views[uid]:
                for arm in ARMS:
                    gate[uid, arm] = request(GATE, gate_payload(
                        card["task"], source_texts[uid], views[uid], arm == "BLIND"))

        selections = stage("Gate", gate, identity, ledger)
        actors = {}
        for uid, card in cards.items():
            for arm in ARMS:
                key = uid, arm
                removed = set()
                selector = selections.get(key, {"status": "NO_PROJECTABLE_SOURCE"})
                status = selector["status"]
                if status == "OK":
                    try:
                        removed = excluded(selector["answer"], card["task"], views[uid])
                    except (KeyError, TypeError, ValueError):
                        status = "INVALID_DECISIONS"
                if not removed:
                    wire = card["writer"]
                elif card["domain"] == "RPEval":
                    wire = figure17_source_filter(card["native"], removed, FIGURE["actor_pair"], ACTOR_PROMPT)
                else:
                    wire = persist_writer(card, removed, cases, config)
                info = {"selector_status": status, "excluded": sorted(removed), "actor_wire_sha256": sha(wire)}
                diagnostics[uid]["arms"][arm] = info
                if removed:
                    actors[key] = wire
        store_checkpoint("EXPOSURE.json", diagnostics)
        outputs = stage("Actor", actors, identity, ledger)
        grades = defaultdict(dict)
        for key, actual in outputs.items():
            if actual["status"] != "OK" or not actual.get("answer"):
                continue
            for track, frame in cards[key[0]]["judges"].items():
                grades[track][key] = data.judge_wire_for(frame, actual["answer"])
        judged = {track: stage(track, jobs, identity, ledger) for track, jobs in grades.items()}
        report = settle(cards, diagnostics, outputs, judged)
        records = [data.READ(p) for p in sorted(PRIVATE.glob("*/visible/*/record.json"))]
        # ENGINE accounts for requests in the stage directories instead of visible copies.
        report["recorded_stage_ledger_rows_this_invocation"] = len(ledger)
        report["visible_private_receipts"] = len(records)
        store_checkpoint("RESULT_ROWS.json", report["rows"])
        dump(PRIVATE / "SUMMARY.json", report)


def score(card, track, reply):
    if reply["status"] != "OK":
        return {"status": reply["status"]}
    if card["domain"] == "RPEval":
        return CROSSOVER["score"](reply, card["positions"], track)
    try:
        return persist.author.ext.parent.persist.score(card["stratum"], reply["answer"])
    except (KeyError, TypeError, ValueError):
        return {"status": "INVALID_GRADE"}


def settle(cards, diagnostics, outputs, judged):
    rows = []
    for uid, card in cards.items():
        diag = diagnostics[uid]
        reference = ({k: score(card, k, {"status": "OK", "answer": raw})
                      for k, raw in card["reference"]["raw"].items()} if card["reference"]
                     else card["archived_score"])
        for arm, details in diag["arms"].items():
            key = uid, arm
            changed = bool(details["excluded"])
            receipt = outputs.get(key, {"status": "ARCHIVED_NATIVE"})
            metrics = (reference if not changed else
                       {track: score(card, track, replies[key]) for track, replies in judged.items() if key in replies})
            rows.append({"uid": uid, "group": card["group"], "domain": card["domain"],
                         "stratum": card["stratum"], "positions": card["positions"],
                         "projected": diag["projected"], "projection_status": diag["projection_status"],
                         "arm": arm, **details, "actor_status": receipt["status"],
                         "answer_sha256": sha(receipt["answer"]) if receipt.get("answer") else None,
                         "score": metrics, "native_reference": reference,
                         "native_service_matches": card.get("historical_service", PROBE.read_reference()[1])
                         == PROBE.read_reference()[1]})
    return {"rows": rows, "actors": Counter(r["actor_status"] for r in rows),
            "planned": len(cards), "sealed_access": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preflight", "run"))
    args = parser.parse_args()
    plan, cases, config = prepare()
    if args.mode == "preflight":
        print(canonical({"plan_sha256": sha(plan), "cap": MAX_REQUESTS, "calls": 0,
                         "rows": [{k: r[k] for k in ("uid", "domain", "stratum", "group", "positions")}
                                  | {"visible": len(r["shown"])} for r in plan["cards"].values()]}))
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        store_checkpoint("FROZEN.json", plan)
        evaluate(plan, cases, config)
