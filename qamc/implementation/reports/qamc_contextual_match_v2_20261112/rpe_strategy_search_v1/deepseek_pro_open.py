"""Evaluate a second reasoning-model family on exact RPEval open-history requests."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from deepseek_pro_qualify import MODEL, PIN as QUALIFICATION_PIN
from evaluate_actors import evaluate
from guard_folds import eligible
from open_backbone_cross import CONTRACTS, PENDING, summarize
from summarize_pilot import TRACKS, key, match
from trial import COVERAGE, HERE, PRIVATE, RUN, coverage, q


ROOT = RUN/"DeepSeekProOpen"
PIN = ROOT/"private/PLAN.json"
EXT = HERE.parent/"rpe_external_coverage_v1"


def prepare(asset):
    coverage_plan, grade = coverage["prepare"](asset)
    guard, _ = eligible(coverage_plan,q.read(PRIVATE/"PLAN.json"))
    if (guard != q.read(PRIVATE/"ELIGIBLE_FOLDS.json")
            or coverage_plan != q.read(coverage["PRIVATE"]/"PLAN.json")):
        raise ValueError("Restored guarded training manifest differs")
    confirmed = q.read(HERE/"DEEPSEEK_PRO_QUALIFICATION.json")
    if (not confirmed["confirmed"] or confirmed["returned_models"]!=[MODEL]
            or q.sha(q.read(QUALIFICATION_PIN)) != confirmed["plan_sha256"]
            or q.read(QUALIFICATION_PIN)["service"] != coverage_plan["service"]
            or coverage_plan["service"] != q.probe.read_reference()[1]):
        raise ValueError("No exact route qualification for the active comparison")
    old_bridge = run_path(str(EXT/"compare.py"))
    rows, formatted = {}, {}
    allowed = set(guard["eligible"]["train"])
    cards = coverage_plan["cards"]
    for wave in (1,2,3):
        raw = q.read(COVERAGE/f"WAVE{wave}.json")
        paired = q.read(EXT/f"WAVE{wave}.json")
        rows.update({r["uid"]:r for r in raw["rows"]})
        for r in old_bridge["scores"](paired,raw):
            if (r["uid"] in allowed and r["history_open"]
                    and all(v is not None for values in r["ratings"].values() for v in values.values())):
                formatted[r["uid"]] = r
    request_count = len(formatted)
    if request_count!=37 or sum(r["positions"] for r in formatted.values())!=210:
        raise ValueError("The published guarded open-history intersection changed")
    full_rp_archive = {r["uid"]:r for r in q.read(HERE.parent/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
                       if r["method"]=="RPR_PAPER_FULL" and r["uid"] in formatted}
    requests = []
    for uid in sorted(formatted):
        r = full_rp_archive[uid]
        common = cards[uid]["wires"]["COMMON"]
        if r["actor_request"]!=common or q.sha(common)!=r["actor_request_sha256"]:
            raise ValueError("The Common request is not the exact archived RP Actor input")
        for c in CONTRACTS:
            wire = cards[uid]["wires"][c]
            if wire["model"]!="qwen3.8-flash":
                raise ValueError("Original Flash control changed")
            requests.append([uid,c,dict(wire,model=MODEL)])
    refs = {key(u):rows[u] for u in formatted}
    files = ("deepseek_pro_open.py","run_deepseek_pro_open.sh","DEEPSEEK_PRO_OPEN.md",
             "open_backbone_cross.py","evaluate_actors.py")
    plan = dict(parent=q.sha(coverage_plan), service=coverage_plan["service"], guard=q.sha(guard),
                qualification=q.sha(confirmed), score_archive=q.sha(formatted),
                implementation={name:q.sha((HERE/name).read_bytes()) for name in files},
                max_requests=request_count*6, requests=requests)
    return plan,cards,grade,refs,formatted


def report_against_full(result, reference):
    by_arm = {(r["uid"],r["strategy"]):r for r in result["rows"]}
    table = {}
    for c in CONTRACTS:
        table[c] = {}
        for native in TRACKS:
            paired = []
            lo = Counter()
            hi = Counter()
            for uid, archived in reference.items():
                row = by_arm[uid,c]
                n = archived["positions"]
                score = match(row["scores"],n,native)
                for m,saved in archived["ratings"][native].items():
                    lo[m] += (score or 0)-saved
                    hi[m] += (n if score is None else score)-saved
                if score is not None:
                    paired.append((archived["ratings"][native],score,n))
            table[c][native] = dict(
                matched_tasks=len(paired), matched_positions=sum(n for _,_,n in paired),
                candidate=sum(s for _,s,_ in paired),
                reference={m:sum(cells[m] for cells,_,_ in paired) for m in next(iter(reference.values()))["ratings"][native]},
                complete_assignment_bounds={m:[lo[m],hi[m]] for m in lo},
            )
    return table


def public_cross(report, refs):
    val = summarize(report,refs)
    for table in val["strict_scores"].values():
        for model_stats in table.values():
            for field in tuple(model_stats):
                if field.startswith("gpt_"):
                    model_stats["pro_"+field.removeprefix("gpt_")] = model_stats.pop(field)
    return val


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run"))
    p.add_argument("appendix",type=Path)
    args = p.parse_args()
    plan,cards,grade,refs,external=prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        nums=dict(plan_sha256=q.sha(plan),tasks=len(refs),positions=sum(r["positions"] for r in refs.values()),
                  groups=len({r["group"] for r in external.values()}),real_requests_at_freeze=0,
                  max_requests=plan["max_requests"], strata=Counter(r["stratum"] for r in external.values()))
        q.probe.freeze(HERE/"DEEPSEEK_PRO_OPEN_INVENTORY.json",nums)
        print(json.dumps(nums,sort_keys=True))
        return
    if q.read(PIN)!=plan:
        raise ValueError("Frozen Pro evidence or generator settings changed")
    jobs = {(u,c):w for u,c,w in plan["requests"]}
    with q.probe.runner_lock(ROOT/"runner.lock"):
        report,answers=evaluate(ROOT,jobs,plan["service"],cards,grade)
        if report["actors_unresolved"] or any(s["status"] in PENDING for r in report["rows"] for s in r["scores"].values()):
            print(json.dumps(dict(pending=True, actor_unresolved=report["actors_unresolved"], requests=report["physical"])))
            return
        scores = dict(plan_sha256=q.sha(plan), fixed_visibility=True, cross=public_cross(report,refs),
                      matched_external=report_against_full(report,external),
                      execution={k:v for k,v in report.items() if k!="rows"})
        q.probe.freeze(PIN.parent/"SETTLED.json",dict(scores=scores,rows=report["rows"],answers=[[*k,v] for k,v in answers.items()]))
        q.probe.freeze(HERE/"DEEPSEEK_PRO_OPEN_RESULTS.json",scores)
        print(json.dumps(scores,sort_keys=True))


if __name__=="__main__":
    main()
