"""Recover verified writer and Detailed-judge chains for supporting-only tasks."""
from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
from qamc.common import parse_object, sha
from copy import deepcopy

HERE = Path(__file__).resolve().parent
STUDIES = ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_qwen_grading_v1",
           "figure17_memgate_wide_v1", "dominant_packet_contrast_v1", "dominant_packet_remainder_v1",
           "dominant_source_rescue_v1", "empty_writer_residuals_v1", "source_balanced_release_crossover_v1",
           "cold_specialist_completion_v1","cold_specialist_bypass_v1","b2_direct_packet_v1","b2_packet_writer_cross_v1","b2_packet_writer_cross_v1_deployment","ipe_admitted_generalist_v1","qwen_fixed_judge_wide_v1")


def receipts(root, wires, service, stage):
    found = defaultdict(set)
    for name in STUDIES:
        for path in (root/name).glob("*/visible/*/record.json"):
            if stage == "writer" and "Judge" in path.parents[2].name:
                continue
            meta = json.loads(path.read_bytes())
            key = meta["request_sha256"]
            if key in wires and meta["reference_config_sha256"] == service and meta["status"] == "OK":
                assert json.loads(path.with_name("request.json").read_bytes()) == wires[key]
                found[key].add(json.loads(path.with_name("response.json").read_bytes())["answer"])
    return found


def audit(ctx):
    with redirect_stdout(StringIO()):
        exposure = run_path(str(HERE.parent/"integrated_preference_gaps_v1/exposure.py"))
    tasks = {}
    writer = {}
    for uid, arms in ctx["paired_rows"].items():
        card = ctx["cards"][uid]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        if "C" in labels or "B" not in labels:
            continue
        total = arms["integrated"][0]
        tasks[uid] = (labels, total)
        if 0 < total < len(labels):
            wire = exposure["writer_requests"][uid]
            writer[sha(wire)] = wire
    service = ctx["qwen"]["service"]
    answers = receipts(ctx["root"], writer, service, "writer")
    wires, by_uid = {}, defaultdict(list)
    for uid,(labels,total) in tasks.items():
        if not 0 < total < len(labels):
            continue
        for answer in answers[sha(exposure["writer_requests"][uid])]:
            frame = ctx["cards"][uid]["score_frames"]["DetailedJudge"]
            wire = dict(deepcopy(frame), model="qwen3.8-flash")
            mark = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"
            assert sum(m["content"].count(mark) for m in wire["messages"]) == 1 and mark not in answer
            for m in wire["messages"]:
                m["content"] = m["content"].replace(mark, answer)
            wires[sha(wire)] = wire
            by_uid[uid].append(sha(wire))
    grades = receipts(ctx["root"], wires, service, "judge")
    archive = ctx["root"] / "qwen_fixed_judge_wide_v1/private/DetailedJudge_ARCHIVE.json"
    archived = {(u, arm): r for u, arm, r in json.loads(archive.read_bytes())}
    for uid, template, arm, _, _, wire in ctx["qwen"]["wires"]:
        key = sha(wire)
        if template == "DetailedJudge" and key in wires:
            assert wire == wires[key]
            rec = archived.get((uid, arm))
            if rec and rec["status"] == "OK" and rec["request_sha256"] == key:
                grades[key].add(rec["answer"])

    # Counts manually attributed to supporting positions in the inspected rationale.
    coded = {"102f76b9adce9ccd": 1, "67ff0c836c20844f": 1, "b64bf07577dcf594": 1}
    counts = []
    matched = set()
    for uid, (labels, total) in tasks.items():
        support = labels.count("B")
        low = max(0, total - (len(labels) - support))
        high = min(total, support)
        basis = "endpoint"
        if 0 < total < len(labels):
            basis = "task_total_only"
            keys = by_uid[uid]
            assert len(keys) == 1
            texts = grades[keys[0]]
            if len(texts) == 1:
                text, = texts
                key = sha(text)[:16]
                if key in coded:
                    assert parse_object(text)["match"] == f"{total}/{len(labels)}"
                    assert low <= coded[key] <= high
                    low = high = coded[key]
                    matched.add(key)
                    basis = "rationale"
        counts.append((support, low, high, basis))
    assert matched == set(coded) and len(counts) == 24
    return {"fields": ["support_positions", "lower", "upper", "basis"],
            "rows": sorted(counts), "totals": [sum(row[i] for row in counts) for i in range(3)]}
