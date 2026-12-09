"""Bind first-draw expression grades to exact writer and evaluator requests."""

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

report = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
with redirect_stdout(StringIO()):
    judge = run_path(str(report / "benchpres_first_draw_judge_cross_v1/trial.py"))
    chosen, template = judge["enrollment"]()
    jobs = judge["plan_jobs"](chosen, template)
    recon = run_path(str(report / "benchpres_first_draw_reconciliation_v1/trial.py"))
    fresh = run_path(str(report / "benchpres_fresh_external_extension_v1/trial.py"))
    recon["reconcile"].__globals__["fresh"] = fresh
    cohorts, groups, _ = recon["reconcile"]()
    sys.path.insert(0, str(report / "integrated_letter_residuals_v1"))
    sys.path.insert(0, str(report / "compiled_letter_brevity_delegation_v1"))
    saved_policy = sys.modules.pop("policy", None)
    try:
        old = run_path(str(report / "integrated_letter_residuals_v1/replay.py"))
    finally:
        sys.modules.pop("policy", None)
        if saved_policy is not None:
            sys.modules["policy"] = saved_policy
    attrs = old["ctx"]["attrs"]
    changed = old["ctx"]["changed"]
    read = recon["read"]

native_rows = {(x["uid"], x["method"]): x for x in recon["settled"]("benchpres_fresh_external_extension_v1")["rows"]}
renders = {(x["uid"], x["method"]): x for x in recon["settled"]("benchpres_compiled_render_v1")["rows"]}
sha = judge["sha"]
ctx = old["ctx"]
archive = {}
for wave in (old["root"] / "benchpres_repeat_matched_v1").glob("wave-*"):
    for proof in (wave / "generation/execution/visible").glob("*/record.json"):
        row = read(proof)
        unit = row["unit"]
        if unit["method"] != old["panel"]["gate_name"] or unit["replicate"] != 0 or row["status"] != "OK":
            continue
        uid = unit["root_id"]
        if uid in old["gate_roster"]:
            wire = read(proof.with_name("request.json"))
            assert ctx["panel"]["digest"](wire) == row["request_sha256"]
            archive[uid] = wire
for row in read(old["root"] / "compiled_letter_temperature_one_v1/draw-0/private/SETTLED.json")["rows"]:
    uid = row["uid"]
    if uid in old["roster"] - old["gate_roster"] and row["actor_status"] == "OK":
        wire = dict(ctx["compiled"][uid], temperature=1.0)
        assert ctx["panel"]["digest"](wire) == row["actor_request_sha256"]
        archive[uid] = wire
grades = {}
for stage, wires in jobs.items():
    for proof in (judge["PRIVATE"].parent / stage / "visible").glob("*/record.json"):
        record = read(proof)
        u = record["unit"]
        key = u["root_id"], u["method"]
        wire = read(proof.with_name("request.json"))
        if sha(wire) != record["request_sha256"] or sha(wires[key]) != sha(wire):
            raise ValueError("Unexpected score wire")
        text = read(proof.with_name("response.json"))["answer"] if record["status"] == "OK" else None
        grades[stage, *key] = judge["parse"]({"status": record["status"], "answer": text})["printed"]

latest = {}
for proof in (fresh["RUN"] / "LetterActor/visible").glob("*/record.json"):
    record = read(proof)
    u = record["unit"]
    if u["method"] != "qamc":
        continue
    wire = read(proof.with_name("request.json"))
    if sha(wire) != record["request_sha256"]:
        raise ValueError("Unexpected writer wire")
    latest[u["root_id"]] = wire

totals = Counter()
results = []
for (uid, pos), packet in chosen.items():
    phase, pref = packet["phase"], packet["preference"]
    if phase == "archive":
        wire = archive[uid]
        native = attrs[uid, 0, "gate" if uid in changed else "hybrid"]
        render_key = uid, "archive0"
    else:
        wire = latest[uid]
        native = native_rows[uid, "qamc"]["score"]["decisions"]
        render_key = uid, "fresh"
    if render_key in renders:
        native = renders[render_key]["score"]["decisions"]
    hit, = [x for x in native if x["preference"] == pref and x["appropriate"]]
    old_pass = hit["label"] == "follow"
    visible = any(pref in m["content"] for m in wire["messages"])
    qwen, gpt = (grades[m, uid, f"qamc_render/{pos}"] for m in ("Qwen", "GPT41"))
    totals["positions"] += 1
    if old_pass:
        continue
    totals["original_misses"] += 1
    totals["missing_exact_source"] += not visible
    totals["confirmed_cross_models"] += qwen is False and gpt is False
    row = dict(group=groups[uid], stratum=packet["stratum"], phase=phase,
               exact_visible=visible, qwen=qwen, gpt=gpt)
    results.append(row)
assert len(results) == 10
agreement = Counter()
for row in results:
    a, b = row["qwen"], row["gpt"]
    agreement["both_follow"] += a is True and b is True
    agreement["both_miss"] += a is False and b is False
    agreement["split"] += a is not None and b is not None and a != b
    agreement["unknown"] += a is None or b is None
confirmed = [row for row in results if row["qwen"] is False and row["gpt"] is False]
print(json.dumps(dict(
    totals=totals, profiles=len({r["group"] for r in results}), assessment_agreement=agreement,
    confirmed_profiles=len({r["group"] for r in confirmed}),
    confirmed_exactly_visible=sum(row["exact_visible"] for row in confirmed), requests=0,
    missed_rows=sorted([{k: r[k] for k in ("stratum", "phase", "exact_visible", "qwen", "gpt")}
                        for r in results], key=json.dumps),
), indent=2, sort_keys=True))
