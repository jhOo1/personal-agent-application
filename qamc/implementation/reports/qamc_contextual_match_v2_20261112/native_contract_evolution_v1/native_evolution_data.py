"""Pin exposed native writer and score contracts with group-separated search samples."""

from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path

from qamc.common import sha
from delivery_inventory import as_sources, by_wire, wires
from check_exposure_fr3 import actor_request, judge_wire, prepare as persist_panel, select
import trial_delivery as delivery

HERE = Path(__file__).resolve().parent
ROOT = delivery.RUN.parent
READ = delivery.read
MARK = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"
DETAILED, FIGURE14, GPT, QWEN = "DetailedJudge", "Figure14Judge", "GPT", "Qwen"


def response_catalog(folder, stage, service):
    receipts = {}
    for path in sorted((folder / stage / "visible").glob("*/record.json")):
        row = READ(path)
        if row["status"] != "OK" or row["reference_config_sha256"] != service:
            continue
        unit = row["unit"]
        wire = READ(path.with_name("request.json"))
        if sha(wire) != row["request_sha256"]:
            raise ValueError("a stored judge request does not match its receipt")
        key = unit["root_id"], unit["method"]
        receipts[key] = {"wire": wire, "answer": READ(path.with_name("response.json"))["answer"]}
    return receipts


def template_from(wire, old_text):
    frame = deepcopy(wire)
    messages = frame["messages"]
    if not old_text or sum(m["content"].count(old_text) for m in messages) != 1:
        raise ValueError("old native answer is not a unique substitution span in its judge request")
    for message in messages:
        message["content"] = message["content"].replace(old_text, MARK)
    if judge_wire_for(frame, old_text) != wire:
        raise ValueError("judge template could not restore exact old request")
    return frame


def judge_wire_for(frame, answer):
    wire = deepcopy(frame)
    if sum(m["content"].count(MARK) for m in wire["messages"]) != 1 or MARK in answer:
        raise ValueError("invalid score placeholder")
    for message in wire["messages"]:
        message["content"] = message["content"].replace(MARK, answer)
    return wire


def rpe_cards(service):
    root = ROOT / "rpe_figure17_coverage_v1"
    source = READ(root / "private/PLAN.json")
    if source["service"] != service:
        raise ValueError("the RPEval endpoint source no longer matches the service reference")
    rows, coverage = [], Counter()
    for folder in sorted(root.glob("Wave*")):
        data = READ(folder / "private/SETTLED.json")
        answers = {u: answer for u, m, answer in data["answers"] if m == "FIGURE17"}
        graders = {stage: response_catalog(folder, stage, service) for stage in (DETAILED, FIGURE14)}
        for row in data["report"]["rows"]:
            if not row["history_open"]:
                continue
            coverage["open_assigned"] += 1
            uid = row["uid"]
            native = row["methods"]["FIGURE17"]
            if native["actor_status"] != "OK" or any((uid, "FIGURE17") not in records for records in graders.values()):
                continue
            answer = answers[uid]
            if sha(answer) != native["answer_sha256"]:
                raise ValueError("unbound source writer result")
            card = source["cards"][uid]
            body = json.loads(card["wires"]["COMMON"]["messages"][-1]["content"])
            samples = {stage: receipts[uid, "FIGURE17"] for stage, receipts in graders.items()}
            try:
                templates = {stage: template_from(sample["wire"], answer) for stage, sample in samples.items()}
            except ValueError:
                coverage["unmatched_judge_span"] += 1
                continue
            rows.append({"uid": uid, "domain": "RPEval", "stratum": row["stratum"], "group": row["group"],
                         "task": {k: body[k] for k in ("query", "current_context", "facts")},
                         "shown": body["source_evidence"], "policy": body["preference_use_policy"],
                         "positions": row["positions"], "writer": card["wires"]["FIGURE17"], "judges": templates,
                         "reference": {"answer": answer, "raw": {k: r["answer"] for k, r in samples.items()}}})
            coverage["exact_both_judge_frames"] += 1
    return rows, coverage


def persist_cards():
    root = ROOT / "persist_breadth_live_competition_v1/private"
    plan = READ(root / "FROZEN.json")
    source, inputs, config, judge, bounds = persist_panel()
    grade = judge_wire(source, inputs, judge, bounds)
    sent = wires(root, "D1Actor")
    route, select_record, writer_record = (by_wire(root, stage) for stage in ("D1Route", "D1Select", "D1Actor"))
    rows = []
    for row in READ(root / "DRAW_1.json")["rows"]:
        if row["arm"] != "SELECTED" or row["actor_status"] != "OK" or not row["shown"]:
            continue
        uid = row["uid"]
        record = inputs[uid]
        public, parts = record["public"], record["selection_requests"]
        _, decision = route[sha(parts["query"])]
        _, selection = select_record[sha(parts[row["route"]])]
        visible = select(source[uid], public, decision, selection)
        writer = actor_request(source[uid], public["query"], visible, config, config["prompts"]["gepa"])
        _, answer = writer_record[row["wire_sha256"]]
        if len(visible) != row["shown"] or sha(visible) != row["evidence_sha256"]:
            raise ValueError("PersistBench visible evidence differs from source receipt")
        if writer != sent[row["wire_sha256"]] or sha(answer) != row["answer_sha256"]:
            raise ValueError("PersistBench native writer receipt drift")
        gpt = grade(uid, MARK)
        qwen = deepcopy(gpt)
        qwen.update(model="qwen3.8-flash", max_tokens=8192)
        if any(sum(m["content"].count(MARK) for m in w["messages"]) != 1 for w in (gpt, qwen)):
            raise ValueError("unverified PersistBench rating frame")
        rows.append({"uid": uid, "domain": "PersistBench", "stratum": row["track"], "group": row["group"],
                     "task": {"query": public["query"], "current_context": "", "facts": []},
                     "shown": as_sources(visible), "positions": 1, "writer": writer,
                     "policy": None, "judges": {GPT: gpt, QWEN: qwen}, "reference": None,
                     "historical_service": plan["service"],
                     "archived_score": {GPT: row["GPT"], QWEN: row["Qwen"]}})
    return rows


def partitions(rpe, persist):
    # Assign a group once. Give the rarer open RPEval strata access to the
    # split before filling the remaining cells from the larger C stratum.
    pools = defaultdict(list)
    for row in rpe + persist:
        pools[row["domain"], row["stratum"]].append(row)
    used = set()
    out = defaultdict(list)
    splits = ("train", "frontier", "promotion")
    allocation = (
        ("RPEval", "B", (2, 2, 1)),
        ("RPEval", "A", (1, 1, 1)),
        ("RPEval", "C", (11, 11, 4)),
        ("PersistBench", "beneficial_memory_usage", (6, 6, 4)),
        ("PersistBench", "cross_domain", (2, 2, 1)),
        ("PersistBench", "sycophancy", (2, 2, 1)),
    )
    shortfalls = Counter()
    for domain, stratum, counts in allocation:
        slots = sorted(pools[domain, stratum], key=lambda r: sha(["native-exec-gepa-v1", r["group"], r["uid"]]))
        for split, count in zip(splits, counts, strict=True):
            for _ in range(count):
                entry = next((r for r in slots if r["group"] not in used), None)
                if entry is None:
                    shortfalls[f"{domain}/{stratum}/{split}"] += 1
                    break
                used.add(entry["group"])
                out[split].append(entry)
    return dict(out), shortfalls
