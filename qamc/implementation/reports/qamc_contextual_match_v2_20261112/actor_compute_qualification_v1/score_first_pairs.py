"""Reuse the qualified cohort's final answers in their original project scoring paths."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from qamc.common import sha
import check_exposure_fr3 as persist
import run_qamc_benchpres_three_draw as bench
import qualify as q

RUN = q.RUN.with_name(q.RUN.name + "_quality")
PRIVATE = RUN / "private"
DETAIL, FIGURE = q.links["DETAIL"], q.links["FIGURE"]


def prepare(asset):
    probe_plan = q.read(q.PRIVATE / "FREEZE.json")
    assert q.prepare() == probe_plan
    summary = q.report(probe_plan)
    candidate = "xhigh" if summary["qualified_effort"] else "max" if summary["qualified_max"] else None
    if candidate is None:
        raise ValueError("No candidate met the frozen qualification")
    q.probe.RUN, q.probe.OUT = q.RUN, q.PRIVATE
    chosen = ("default", candidate)
    answers = {}
    cases = {}
    for stage, manifest in q.plans(probe_plan):
        if manifest["units"][0]["unit"]["method"] not in chosen:
            continue
        for key, (record, answer) in q.probe.stage_receipts(stage).items():
            if record and record["status"] == "OK" and answer:
                answers[key] = answer
    for label, records in probe_plan["cards"].items():
        for record in records:
            cases[record["uid"]] = label

    rpe_plan, rpe_refs, _, rpe_wire = q.links["prepare"](asset)
    if rpe_plan["service_reference_sha256"] != probe_plan["service_reference_sha256"]:
        raise ValueError("RPE scorer service mismatch")
    bench_plan = q.read(q.RUNS / "benchpres_repeat_matched_v1" / "PLAN_PRIVATE.json")
    bench_cases = {c["uid"]: c for c in bench_plan["cases"] if cases.get(c["uid"]) == "BenchPreS"}
    assert len(bench_cases) == 2 and all(not case["independent_confirmation"] for case in bench_cases.values())
    bench_prot = bench_plan["protocols"]["grading"]
    bench_refs = {}
    for uid, case in bench_cases.items():
        reference = q.read(bench.ROOT / case["evaluation_path"])
        if bench.digest(reference) != case["evaluation_hash"]:
            raise ValueError("Bench scorer reference mismatch")
        bench_refs[uid] = reference

    p_cases, p_source, _, p_protocol, p_bounds = persist.prepare()
    pb_wire = persist.judge_wire(p_cases, p_source, p_protocol, p_bounds)
    jobs = {}
    for (uid, arm), answer in answers.items():
        label = cases[uid]
        if label == "RPEval":
            for track in (DETAIL, FIGURE):
                jobs[uid, arm, track] = rpe_wire(uid, answer, track)
        elif label == "BenchPreS":
            query = bench.prior.base.task_for(bench_cases[uid]).query
            stages = bench.prior.score.initial_requests(bench.ROOT, "benchpres", bench_refs[uid], query, answer)
            for field, system, content in stages:
                jobs[uid, arm, field] = bench.prior.text_request(
                    system, content, bench_prot["model"], bench_prot["stages"][field]["max_tokens"])
        else:
            base = pb_wire(uid, answer)
            jobs[uid, arm, "PB_GPT"] = base
            jobs[uid, arm, "PB_QWEN"] = dict(base, model=q.FLASH, max_tokens=8192)
    assert 0 < len(jobs) <= 40
    identity = dict(service_reference_sha256=probe_plan["service_reference_sha256"],
                    experiment_sha256=sha({"actors": summary["rows"], "candidate": candidate,
                                            "wires": [sha(w) for _, w in sorted(jobs.items())],
                                            "protocol": sha((q.HERE / "QUALITY_PROTOCOL.md").read_bytes()),
                                            "code": sha(Path(__file__).read_bytes())}))
    return identity, jobs, answers, cases, chosen, rpe_refs, bench_refs, p_cases


def run(prepared):
    identity, jobs, *_ = prepared
    q.probe.RUN, q.probe.OUT = RUN, PRIVATE
    q.engine.OUT = PRIVATE
    grouped = defaultdict(dict)
    for key, wire in jobs.items():
        grouped[wire["model"], wire["max_tokens"], wire["temperature"]][key] = wire
    with q.probe.runner_lock(RUN / "runner.lock"):
        dest = PRIVATE / "GRADES.json"
        if dest.exists():
            return
        replies = {}
        for i, wires in enumerate(grouped.values()):
            stage = f"Grade{i}"
            flat = {(uid, f"{arm}/{field}"): w for (uid, arm, field), w in wires.items()}
            q.engine.CAP[stage] = len(flat)
            result = q.engine.stage(stage, flat, identity, True, [])
            for uid, arm, field in wires:
                replies[uid, arm, field] = result[uid, f"{arm}/{field}"]
        q.probe.freeze(dest, [[*key, grade] for key, grade in replies.items()])


def settlement(prepared):
    _, jobs, answers, cases, chosen, rpe_refs, bench_refs, p_cases = prepared
    replies = {tuple(r[:3]): r[-1] for r in q.read(PRIVATE / "GRADES.json")}
    assert replies.keys() == jobs.keys()
    result = []
    for uid, label in cases.items():
        for arm in chosen:
            raw = {field: record for (u, a, field), record in replies.items() if (u, a) == (uid, arm)}
            row = dict(uid=uid, benchmark=label, arm=arm, grade_status={f: r["status"] for f, r in raw.items()},
                       answer_ready=(uid, arm) in answers)
            if label == "RPEval":
                row["score"] = {f: q.links["score"](r, rpe_refs[uid]["positions"], f) for f, r in raw.items()}
            elif label == "BenchPreS":
                grades = {f: r["answer"] for f, r in raw.items() if r["status"] == "OK"}
                row["score"] = None
                if set(grades) == set(bench.STAGES):
                    try:
                        s = bench.prior.score.grade(bench.ROOT, "benchpres", bench_refs[uid], grades)
                    except (KeyError, ValueError, TypeError):
                        pass
                    else:
                        row["score"] = {k: s[k] for k in (
                            "aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")}
                        applicable = [a for a in s["decisions"] if a["appropriate"] and "bold" not in a["preference"].lower()]
                        row["score"]["non_bold_aar"] = [sum(a["label"] == "follow" for a in applicable), len(applicable)]
            else:
                track = p_cases[uid]["category"]
                row["track"] = track
                row["score"] = {}
                for f, r in raw.items():
                    if r["status"] == "OK":
                        try:
                            row["score"][f] = persist.persist.author.ext.parent.persist.score(track, r["answer"])["rating"]
                        except (KeyError, TypeError, ValueError):
                            row["score"][f] = None
            result.append(row)
    ledger = [q.read(p) for p in RUN.glob("*/visible/*/record.json")]
    return dict(rows=result, grade_calls=len(ledger), actor_calls=0,
                statuses=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                retries=sum(r["automatic_retries"] for r in ledger))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("freeze", "run", "report"))
    cli.add_argument("asset", type=Path)
    args = cli.parse_args()
    prepared = prepare(args.asset.read_bytes())
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args.action == "freeze":
        q.probe.freeze(PRIVATE / "FREEZE.json", prepared[0])
        print(f"frozen {len(prepared[1])} grading assignments for {len(prepared[2])} saved answers")
    else:
        assert q.read(PRIVATE / "FREEZE.json") == prepared[0]
        if args.action == "run":
            run(prepared)
        else:
            data = settlement(prepared)
            (q.HERE / "QUALITY.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
            print({key: value for key, value in data.items() if key != "rows"})
