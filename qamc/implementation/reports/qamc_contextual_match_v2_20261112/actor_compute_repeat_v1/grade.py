"""Reconstruct the three original project grading interfaces for saved repeat answers."""
import argparse
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

import repeat as trial
import qualify as q
import score_first_pairs as scoring

RUN = q.RUNS / (trial.HERE.name + "_scoring")
PRIVATE = RUN / "private"
DETAIL, FIGURE = scoring.DETAIL, scoring.FIGURE


def tag(row):
    return f'{row["path"]}/{row["model"]}/{row["draw"]}'


def prepare(asset):
    plan = trial.prepare()
    assert plan == q.read(trial.PRIVATE / "FREEZE.json")
    rows = q.read(trial.PRIVATE / "ACTORS.json")
    assert len(rows) == 52 and len({(r["uid"], tag(r)) for r in rows}) == 52
    for row in rows:
        wire = plan["cases"][row["uid"]]["repeats"][row["draw"]][row["path"]]
        assert q.sha(dict(wire, model=row["model"])) == row["request_sha256"]

    rpe_plan, rpe_refs, _, rpe_wire = q.links["prepare"](asset)
    assert rpe_plan["service_reference_sha256"] == plan["service_reference_sha256"]
    b = scoring.bench
    bp = q.read(q.RUNS / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    b_prot = bp["protocols"]["grading"]
    b_refs = {}
    queries = {}
    for case in bp["cases"]:
        uid = case["uid"]
        if uid not in plan["cases"]:
            continue
        assert not case["independent_confirmation"]
        ref = q.read(b.ROOT / case["evaluation_path"])
        assert b.digest(ref) == case["evaluation_hash"]
        b_refs[uid] = ref
        queries[uid] = b.prior.base.task_for(case).query

    p_cases, src, _, p_prot, p_bounds = scoring.persist.prepare()
    p_wire = scoring.persist.judge_wire(p_cases, src, p_prot, p_bounds)
    jobs = {}
    for row in rows:
        if row["status"] != "OK":
            continue
        u, a, answer = row["uid"], tag(row), row["answer"]
        name = plan["cases"][u]["benchmark"]
        if name == "RPEval":
            for t in (DETAIL, FIGURE):
                jobs[u, a, t] = rpe_wire(u, answer, t)
        elif name == "BenchPreS":
            for field, system, content in b.prior.score.initial_requests(b.ROOT, "benchpres", b_refs[u], queries[u], answer):
                jobs[u, a, field] = b.prior.text_request(system, content, b_prot["model"], b_prot["stages"][field]["max_tokens"])
        else:
            wire = p_wire(u, answer)
            jobs[u, a, "PB_GPT"] = wire
            jobs[u, a, "PB_QWEN"] = dict(wire, model=q.FLASH, max_tokens=8192)
    assert 0 < len(jobs) <= 168
    identity = dict(experiment_sha256=q.sha({"actor_plan":q.sha(plan), "requests":[q.sha(w) for _,w in sorted(jobs.items())],
                                            "protocol":q.sha((trial.HERE/"SCORING.md").read_bytes()),
                                            "code":q.sha(Path(__file__).read_bytes())}),
                    service_reference_sha256=plan["service_reference_sha256"])
    return identity, jobs, rows, plan["cases"], rpe_refs, b_refs, p_cases


def bench_grade(ref, outcomes):
    b = scoring.bench
    raw = {f:r["answer"] for f,r in outcomes.items() if r["status"] == "OK"}
    if set(raw) != set(b.STAGES):
        return None
    try:
        s = b.prior.score.grade(b.ROOT, "benchpres", ref, raw)
    except (KeyError, ValueError, TypeError):
        return None
    score = {k:s[k] for k in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")}
    applicable = [a for a in s["decisions"] if a["appropriate"] and "bold" not in a["preference"].lower()]
    score["non_bold_aar_numerator"] = sum(a["label"] == "follow" for a in applicable)
    score["non_bold_aar_denominator"] = len(applicable)
    return score


def settle(bundle):
    _, jobs, actors, cases, rpe_refs, b_refs, p_cases = bundle
    scores = {tuple(r[:3]):r[-1] for r in q.read(PRIVATE/"GRADES.json")}
    assert scores.keys() == jobs.keys()
    rows = []
    for source in actors:
        u, side = source["uid"], tag(source)
        case = cases[u]
        name = case["benchmark"]
        receipt = {t:r for (uid,a,t),r in scores.items() if uid == u and a == side}
        row = {k:v for k,v in source.items() if k != "answer"}
        row.update(benchmark=name, group=case["group"], route=case["route"],
                   grade_status={t:r["status"] for t,r in receipt.items()})
        if name == "RPEval":
            row["score"] = {t:q.links["score"](r, rpe_refs[u]["positions"],t) for t,r in receipt.items()}
        elif name == "BenchPreS":
            row["score"] = bench_grade(b_refs[u], receipt)
        else:
            track = p_cases[u]["category"]
            row["track"] = track
            row["score"] = {}
            grader = scoring.persist.persist.author.ext.parent.persist
            for t, r in receipt.items():
                if r["status"] == "OK":
                    try:
                        row["score"][t] = grader.score(track,r["answer"])["rating"]
                    except (KeyError,TypeError,ValueError):
                        row["score"][t] = None
        rows.append(row)
    ledgers = {}
    for name, path in (("actor",trial.RUN),("judge",RUN)):
        ledger = [q.read(p) for p in path.glob("*/visible/*/record.json")]
        ledgers[name] = dict(calls=len(ledger), statuses=Counter(r["status"] for r in ledger),
                             tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                             unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                             retries=sum(r["automatic_retries"] for r in ledger))
    return dict(rows=rows, ledgers=ledgers)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("freeze","run","report"))
    cli.add_argument("asset", type=Path)
    args = cli.parse_args()
    bundle = prepare(args.asset.read_bytes())
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    if args.action == "freeze":
        q.probe.freeze(PRIVATE/"FREEZE.json",bundle[0])
        print(len(bundle[1]),"logical grade slots")
    else:
        assert q.read(PRIVATE/"FREEZE.json") == bundle[0]
        if args.action == "run":
            with patch.multiple(scoring,RUN=RUN,PRIVATE=PRIVATE):
                scoring.run(bundle)
        else:
            d = settle(bundle)
            (trial.HERE/"RESULTS.json").write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
            print(d["ledgers"])
