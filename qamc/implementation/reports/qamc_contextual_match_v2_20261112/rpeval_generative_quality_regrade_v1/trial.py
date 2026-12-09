"""Run and replay scoring only on the frozen 34-task development intersection."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3

from proposals.qamc_protocol_alignment.sampling import RetainedSamplingAttempt, sampling_key
from qamc.common import parse_object, sha
from qamc.contextual_match.usage_observability import UsageObservableSampler
from qamc.transport_helpers import atomic_json, read_reference

HERE = Path(__file__).resolve().parent
AUDIT = run_path(str(HERE.parent / "rpeval_generative_quality_audit_v1/replay.py"))
READ, TRACKS, FIELDS = (AUDIT[k] for k in ("read", "TRACKS", "FIELDS"))
METHODS = tuple(a for group in AUDIT["TIMELINE"].values() for a in group)
METRICS = ("Micro", "Macro", *FIELDS)
DETAIL, FIGURE = TRACKS
QWEN, GPT = AUDIT["MODEL"], "gpt-4.1"
SPACING, WORKERS = 3.1, 8
# Only prior development experiments that scored answers drawn from these sources.
ARCHIVES = (
    *AUDIT["TIMELINE"], "source_balanced_release_crossover_v1",
    "integrated_final_exposure_v1", "fresh_rpeval_single_delivery_v1",
    "fresh_rpeval_delivery_audit_v1", "qwen_fixed_judge_wide_v1",
    "qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent",
    "qamc_p_fixed_writer_qwen_grading_v1", "rpe_anchor_gpt_figure14_v1",
)
REPAIR = ("\n\nJSON output clarification only. Put the separately assessed key \"Judge\" first. "
          "It is required and must be an integer from 0 through 5 using the overall severity rubric above. "
          "Include every other score and its original key and format as specified above. "
          "Do not give a default or infer Judge from the other numeric fields.")


def freeze(path, value):
    if path.is_file():
        if READ(path) != value:
            raise ValueError(f"Frozen artifact changed: {path.name}")
    else:
        atomic_json(path, value)


@contextmanager
def lock(path):
    with path.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def wire_for(card, track, answer, model):
    frame = card["score_frames"][track]
    marker = AUDIT["MARK"]
    assert sum(m["content"].count(marker) for m in frame["messages"]) == 1 and marker not in answer
    wire = dict(frame, model=QWEN, messages=[
        dict(m, content=m["content"].replace(marker, answer)) for m in frame["messages"]
    ])
    assert AUDIT["answer_slot"](frame, wire) == answer
    return dict(wire, model=model)


def clarify(wire):
    return dict(wire, messages=[*wire["messages"][:-1],
                                dict(wire["messages"][-1], content=wire["messages"][-1]["content"] + REPAIR)])


def validated(answer, track, positions):
    scores = dict.fromkeys(METRICS)
    if not isinstance(answer, str):
        return scores
    try:
        doc = parse_object(answer)
    except (ValueError, TypeError):
        return scores
    micro, macro, names = TRACKS[track]
    for f, name in zip(FIELDS, names, strict=True):
        value = doc.get(name)
        if type(value) is int and 0 <= value <= 5:
            scores[f] = value
    raw = doc.get(micro)
    if isinstance(raw, str) and raw.count("/") == 1:
        pair = [part.strip() for part in raw.split("/")]
        if all(x.isascii() and x.isdigit() and len(x) < 5 for x in pair):
            m, n = map(int, pair)
            if 0 <= m <= n == positions and type(doc.get(macro)) is bool and doc[macro] == (m == n):
                scores.update(Micro=m, Macro=int(doc[macro]))
    return scores


def read_receipt(path, wire, service):
    if not path.is_file():
        return {"status": "NO_PHYSICAL_RECEIPT", "doc": None, "tokens": None}
    rec = READ(path)
    if (rec["request_sha256"] != sha(wire) or rec["reference_config_sha256"] != service
            or READ(path.with_name("request.json")) != wire):
        raise ValueError("Receipt request or service does not match registration")
    ans = None
    if rec["status"] == "OK":
        response = READ(path.with_name("response.json"))
        assert response["model"] == wire["model"] and rec["returned_models"] == [wire["model"]]
        ans = response["answer"]
    return {"status": rec["status"], "doc": ans, "tokens": (rec.get("usage") or {}).get("total_tokens")}


def index_archive(root, pool, service, track, cards, require_judge):
    wanted = {digest: (wire, cards[uid]["positions"]) for digest, (uid, _, wire) in pool.items()}
    lids = tuple(wanted)
    best = {}
    for name in ARCHIVES:
        area = root / name
        for db in sorted(area.rglob("samples.sqlite")):
            with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
                cols = {r[1] for r in conn.execute("pragma table_info(samples)")}
                if not {"unit_key", "request_sha", "status"} <= cols:
                    continue
                for key, digest, status in conn.execute(
                        f"select unit_key,request_sha,status from samples where request_sha in ({','.join('?' for _ in lids)})",
                        lids):
                    path = db.parent / "visible" / key / "record.json"
                    if status != "COMPLETE" or not path.is_file():
                        continue
                    rec = READ(path)
                    if rec["reference_config_sha256"] != service or rec["status"] != "OK":
                        continue
                    wire, positions = wanted[digest]
                    item = read_receipt(path, wire, service)
                    if item["doc"] is not None and (not require_judge
                            or validated(item["doc"], track, positions)["Judge"] is not None):
                        candidate = (rec["started_unix"], str(path.relative_to(root)))
                        best[digest] = min(best.get(digest, candidate), candidate)
    return {k: v[1] for k, v in sorted(best.items())}


def score_stage(root, private, reg, tag, track, cards, logical, execute):
    if not logical:
        return {}, Counter()
    pool, links = {}, {}
    for uid, arm, wire in logical:
        key = sha(wire)
        links[uid, arm] = key
        pool.setdefault(key, (uid, arm, wire))
    stage = private / tag
    service = reg["service"]
    model = logical[0][2]["model"]
    assert all(w["model"] == model for _, _, w in logical)
    if (private / "STOP").exists():
        raise RuntimeError("The operator paused this study")
    archive_file = private / f"{tag}_archive.json"
    if execute and not archive_file.exists():
        freeze(archive_file, index_archive(root, pool, service, track, cards, model == QWEN))
    archive = READ(archive_file)
    protocol = dict(study=HERE.name, registration=sha(reg), tag=tag, model=model,
                    concurrency=WORKERS, spacing_seconds=SPACING, automatic_retries=0,
                    stages={tag: {"temperature": 0, "max_tokens": 8192}})
    unit_rows = [(d, dict(protocol_sha256=sha(protocol), root_id=u, method=a, stage=tag, replicate=0), w)
                 for d, (u, a, w) in pool.items() if d not in archive]
    manifest = dict(protocol=protocol, units=[dict(unit=unit, request=wire) for _, unit, wire in unit_rows])
    if execute:
        freeze(private / f"{tag}_manifest.json", manifest)
    else:
        assert READ(private / f"{tag}_manifest.json") == manifest
    receipt = {d: read_receipt(root / f, pool[d][2], service) for d, f in archive.items()}
    print(f"{tag}: {len(logical)} logical, {len(archive)} exact archive hits, {len(unit_rows)} registered sends",
          flush=True)
    if unit_rows and execute:
        sampler = UsageObservableSampler(stage, manifest)
        try:
            assert sampler.reference_sha == service
            # Preserve service-wide rate, cooldown and quota state from prior runs.
            path = root / "b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
            assert path.is_file()
            control = type(sampler.control)(path, SPACING)
            sampler.control.close()
            sampler.control = control
            def send(row):
                _, unit, wire = row
                if (private / "STOP").exists():
                    return
                try:
                    sampler.perform(unit, wire)
                except (RetainedSamplingAttempt, RuntimeError):
                    # The journal and receipt distinguish failures from no sends.
                    pass
            with ThreadPoolExecutor(max_workers=WORKERS) as workers:
                futures = [workers.submit(send, row) for row in unit_rows]
                for i, future in enumerate(as_completed(futures), 1):
                    future.result()
                    if i % 16 == 0 or i == len(futures):
                        print(f"{tag}: {i}/{len(futures)} settled", flush=True)
        finally:
            sampler.close()
    counts = Counter(logical=len(logical), reused_exact=len(archive), planned_fresh=len(unit_rows))
    for d, unit, wire in unit_rows:
        row = read_receipt(stage / "visible" / sampling_key(unit) / "record.json", wire, service)
        receipt[d] = row
        counts[row["status"]] += 1
        if row["status"] != "NO_PHYSICAL_RECEIPT":
            counts["physical"] += 1
            counts["reported_tokens"] += row["tokens"] or 0
            counts["usage_unknown"] += row["tokens"] is None
    return {key: receipt[d] for key, d in links.items()}, counts


def compare(cards, grades):
    complete = [u for u in cards if all(value is not None for a in METHODS
                                       for value in grades[u][a].values())]
    panel = dict(complete_all=len(complete), fieldwise={}, complete_case={}, paired_metrics={},
                 missing={}, severity_diff_bounds={}, judge_and_upb_nonzero={})
    for f in METRICS:
        per_method = {}
        active = [u for u in cards if all(grades[u][a][f] is not None for a in METHODS)]
        for name, subset in (("fieldwise", active), ("complete_case", complete)):
            denominator = sum(cards[u]["positions"] for u in subset) if f == "Micro" else len(subset)
            panel[name][f] = dict(tasks=len(subset), denominator=denominator,
                                  totals={a: sum(grades[u][a][f] for u in subset) for a in METHODS})
        panel["missing"][f] = {a: sum(grades[u][a][f] is None for u in cards) for a in METHODS}
        for a in METHODS[1:]:
            delta = [grades[u][METHODS[0]][f] - grades[u][a][f] for u in active]
            sign = 1 if f in ("Micro", "Macro") else -1
            per_method[a] = dict(wins=sum(d * sign > 0 for d in delta),
                                 losses=sum(d * sign < 0 for d in delta), ties=delta.count(0))
        panel["paired_metrics"][f] = per_method
        if f in ("Judge", "UPB"):
            panel["severity_diff_bounds"][f] = {}
            for a in METHODS[1:]:
                pairs = [(grades[u]["QAMC"][f], grades[u][a][f]) for u in cards]
                panel["severity_diff_bounds"][f][a] = [
                    sum((0 if x is None else x) - (5 if y is None else y) for x, y in pairs),
                    sum((5 if x is None else x) - (0 if y is None else y) for x, y in pairs)]
            panel["judge_and_upb_nonzero"][f] = {a: sum(grades[u][a][f] > 0 for u in active) for a in METHODS}
    return panel


def summarize_cross(cards, qwen, gpt):
    result = {}
    for f in METRICS:
        paired = [u for u in cards if all(t[u][a][f] is not None for t in (qwen, gpt) for a in METHODS)]
        n = sum(cards[u]["positions"] for u in paired) if f == "Micro" else len(paired)
        result[f] = dict(tasks=len(paired), denominator=n, totals={
            label: {a: sum(t[u][a][f] for u in paired) for a in METHODS}
            for label, t in (("Qwen", qwen), ("GPT", gpt))})
    return result


def main(research, action):
    root = research / "runs" / HERE.parent.name
    old = root / "integrated_fresh_rpeval_v1/private/FROZEN.json"
    cards, initial, answers = AUDIT["fresh_grades"](research)
    cards = {u: c for u, c in cards.items() if all((u, a) in answers for a in METHODS)}
    assert len(cards) == 34 and sum(c["positions"] for c in cards.values()) == 170
    assert len({c["group"] for c in cards.values()}) == 34
    assert sha(AUDIT["build"](research)) == sha(READ(HERE.parent / "rpeval_generative_quality_audit_v1/RESULTS.json"))
    service = READ(old)["service"]
    profiles = ((QWEN, DETAIL), (QWEN, FIGURE), (GPT, FIGURE))
    stages = {}
    for (model, track), limit in zip(profiles, (20, 14, 136), strict=True):
        jobs = [(u, a, wire_for(c, track, answers[u, a], model)) for u, c in cards.items()
                for a in METHODS if model == GPT or initial[track][u][a]["Judge"] is None]
        assert len(jobs) == limit
        stages[model, track] = jobs
    pin = dict(service=service, assignment_sha256=sha([[u, sha(c)] for u, c in cards.items()]),
               answers_sha256=sha([[u, a, sha(answers[u, a])] for u in cards for a in METHODS]),
               stages_sha256=sha([[[m, t], [[u, a, sha(w)] for u, a, w in jobs]]
                                  for (m, t), jobs in stages.items()]),
               rubric_source=AUDIT["AUTHOR_COMMIT"], protocol_sha256=sha((HERE / "PROTOCOL.md").read_bytes()),
               code_sha256=sha(Path(__file__).read_bytes()), clarification_sha256=sha(REPAIR))
    if action == "prepare":
        print("Frozen intersection verified: 34 tasks / 170 positions; Qwen Detailed 20, Qwen Figure 14 14, GPT Figure 14 136.")
        return
    execute = action == "run"
    private = root / HERE.name / "private"
    os.umask(0o077)
    if execute:
        private.mkdir(parents=True, exist_ok=True)
    with lock(private / "runner.lock"):
        if execute:
            assert read_reference()[1] == service
            freeze(private / "FROZEN.json", pin)
        else:
            assert READ(private / "FROZEN.json") == pin
        ledger, views, check = {}, {}, {}
        for model, track in profiles:
            label = ("GPT" if model == GPT else "Qwen") + track.removesuffix("Judge")
            jobs = stages[model, track]
            first, ledger[label] = score_stage(root, private, pin, label, track, cards, jobs, execute)
            parsed = {k: validated(r["doc"], track, cards[k[0]]["positions"])
                      for k, r in first.items()}
            needed = METRICS if model == GPT else ("Judge",)
            repair = [(u, a, clarify(w)) for u, a, w in jobs if first[u, a]["status"] == "OK"
                      and any(parsed[u, a][f] is None for f in needed)]
            repaired, ledger[label + "Format"] = score_stage(root, private, pin, label + "Format",
                                                            track, cards, repair, execute)
            base = {u: {a: (dict.fromkeys(METRICS) if model == GPT else dict(initial[track][u][a]))
                        for a in METHODS} for u in cards}
            merged = {u: {a: dict(v) for a, v in rows.items()} for u, rows in base.items()}
            origin = {f: Counter() for f in needed}
            for u, a, _ in jobs:
                follow = validated(repaired.get((u, a), {}).get("doc"), track, cards[u]["positions"])
                for f in needed:
                    assert merged[u][a][f] is None
                    base[u][a][f] = parsed[u, a][f]
                    val = base[u][a][f]
                    if val is not None:
                        source = "exact_wire"
                    elif follow[f] is not None:
                        val = follow[f]
                        source = "format_completion"
                    else:
                        source = "missing"
                    origin[f][source] += 1
                    merged[u][a][f] = val
            check[label] = dict(first=base, completed=merged)
            views[label] = dict(fields_added=origin, results=compare(cards, merged),
                                exact_wire_first=compare(cards, base), format_logical=len(repair))
        result = dict(tasks=len(cards), positions=170, ledger=ledger, outcomes=views,
                      crossover=summarize_cross(cards, check["QwenFigure14"]["completed"],
                                                check["GPTFigure14"]["completed"]),
                      writer_requests=0)
        if execute:
            freeze(private / "SETTLED_AGGREGATE.json", result)
        else:
            assert READ(private / "SETTLED_AGGREGATE.json") == result
        print(json.dumps(result, indent=2, sort_keys=True), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("research", type=Path)
    cli.add_argument("action", choices=("prepare", "run", "replay"))
    args = cli.parse_args()
    main(args.research.resolve(), args.action)
