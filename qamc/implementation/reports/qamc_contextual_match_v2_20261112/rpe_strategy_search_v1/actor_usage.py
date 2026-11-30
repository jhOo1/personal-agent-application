"""Reconcile fixed-cap generation and actual resource use for first-round RPEval strategies."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median

from guard_folds import digest


BASE = Path(__file__).resolve().parent
RUN = BASE.parents[2]/"runs"/BASE.parent.name
EVOLUTION = RUN/BASE.name/"EvolutionRound1/CandidateMeasures"
COVERAGE = RUN/"rpe_figure17_coverage_v1"
PENDING = {"UNISSUED", "PENDING_DELIVERY_UNKNOWN"}


def read(path):
    return json.loads(path.read_bytes())


def load_stage(stage_root, stage):
    manifest = read(stage_root/"private"/f"{stage}_MANIFEST.json")
    units = {digest(item["unit"]):item for item in manifest["units"]}
    if len(units) != len(manifest["units"]):
        raise ValueError("Duplicate planned unit")
    records = {}
    for path in (stage_root/stage/"visible").glob("*/record.json"):
        row = read(path)
        k = digest(row["unit"])
        if k in records or k not in units or row["request_sha256"] != digest(units[k]["request"]):
            raise ValueError("Unexpected or changed physical receipt")
        records[k] = row
    return [(item,records.get(k)) for k,item in units.items()]


def numeric_summary(records,f):
    xs = [v for rec in records if (v:=f(rec)) is not None]
    return dict(known=len(xs), total=sum(xs), median=median(xs) if xs else None,
                max=max(xs) if xs else None)


def summarize(records):
    finished = [r for r in records if r["status"] not in PENDING]
    complete = [r for r in finished if r["status"]=="OK"]
    length = [r for r in finished if r["status"]=="KNOWN_LENGTH_FAILURE"]
    return dict(physical=len(records), statuses=Counter(r["status"] for r in records),
                retries=sum(r["automatic_retries"] for r in records),
                reported_total_tokens=numeric_summary(finished,lambda r:(r.get("usage") or {}).get("total_tokens")),
                ok_total_tokens=numeric_summary(complete,lambda r:(r.get("usage") or {}).get("total_tokens")),
                ok_latency_seconds=numeric_summary(complete,lambda r:r.get("elapsed_seconds")),
                length_finish_reasons=Counter(r.get("finish_reason") or "UNKNOWN" for r in length),
                length_requested_caps=Counter(r["requested_max_tokens"] for r in length),
                length_reported_completion=numeric_summary(
                    length,lambda r:(r.get("usage") or {}).get("completion_tokens")),
                length_completion_less_reported_reasoning=numeric_summary(
                    length,lambda r:r.get("reported_completion_minus_reasoning_tokens")))


def audit():
    active = load_stage(EVOLUTION,"StrategyActor")
    roster = {job["unit"]["root_id"] for job,_ in active}
    by_method = defaultdict(list)
    assigned = Counter()
    for item, rec in active:
        method = item["unit"]["method"]
        assigned[method] += 1
        if rec:
            by_method[method].append(rec)
    baseline = defaultdict(dict)
    for wave in range(1,4):
        for job,rec in load_stage(COVERAGE/f"Wave{wave}", "ContractActor"):
            item = job["unit"]
            root, method = item["root_id"], item["method"]
            if root in roster and rec:
                if root in baseline[method]:
                    raise ValueError("Duplicate archived physical receipt")
                baseline[method][root] = rec
    rows = [r for _,r in active if r]
    return dict(tasks=len(roster), logical=len(active), still_unissued=len(active)-len(rows),
                settled=len(active)==len(rows) and not any(r["status"] in PENDING for r in rows),
                strategy_total=summarize(rows), methods={
                    m:dict(assigned=n,**summarize(by_method[m])) for m,n in sorted(assigned.items())},
                archived_matched_cohort={m:dict(assigned=len(roster),**summarize(list(recs.values())))
                                         for m,recs in sorted(baseline.items())})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    opts = parser.parse_args()
    report = audit()
    if opts.output:
        if not report["settled"]:
            raise ValueError("Live preview is not a frozen settlement")
        opts.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    else:
        print(json.dumps({k:v for k,v in report.items() if k!="methods"},sort_keys=True))
