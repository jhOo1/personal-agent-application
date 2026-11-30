"""Replay terminal decision-delivery comparisons without model calls."""
from collections import Counter
import json
from pathlib import Path

from compare_controls import load_verified_scores
from summarize_pilot import TRACKS, match
import trial


def pair(left, right, cap):
    common = [(a,b,n) for a,b,n in zip(left,right,cap,strict=True) if a is not None and b is not None]
    lower = sum((0 if b is None else b)-(n if a is None else a)
                for a,b,n in zip(left,right,cap,strict=True))
    upper = sum((n if b is None else b)-(0 if a is None else a)
                for a,b,n in zip(left,right,cap,strict=True))
    return dict(common=len(common),positions=sum(n for _,_,n in common),free=sum(a for a,_,_ in common),
                locked=sum(b for _,b,_ in common), wins=sum(b>a for a,b,_ in common),
                losses=sum(b<a for a,b,_ in common),delta_bounds=[lower,upper],
                exact_free=sum(a==n for a,_,n in common),exact_locked=sum(b==n for _,b,n in common))


def rpe_report(rows, plan):
    reference = {}
    parent = trial.BASE/"rpe_figure17_coverage_v1"
    for wave in (1,2,3):
        for r in trial.q.read(parent/f"WAVE{wave}.json")["rows"]:
            if r["uid"] in plan:
                if not r["history_open"] or r["positions"]!=plan[r["uid"]]["positions"]:
                    raise ValueError("Open-history reference mismatch")
                reference[r["uid"]] = r["methods"]["FIGURE17"]["scores"]
    totals = {}
    for track in TRACKS:
        n = [c["positions"] for c in plan.values()]
        a,b = ([match(rows[u,m]["scores"],plan[u]["positions"],track) for u in plan] for m in ("FREE","LOCKED"))
        labeled = pair(a,b,n)
        use_ref = [match(reference[u],plan[u]["positions"],track) for u in plan]
        common_ref = [p for p in zip(a,b,use_ref,strict=True) if None not in p]
        labeled["three_way_count"] = len(common_ref)
        labeled["three_way_scores"] = [sum(t) for t in zip(*common_ref,strict=True)] if common_ref else [0]*3
        totals[track] = labeled
    both_grades = [
        [match(rows[u,m]["scores"],c["positions"],t) for t in TRACKS for m in ("FREE","LOCKED")]
        for u,c in plan.items()
    ]
    both_wins = sum(x[1]>x[0] and x[3]>x[2] for x in both_grades if None not in x)
    severity = {m:{field:sum(rows[u,m]["scores"][TRACKS[0]][field] for u in plan if all(
                       rows[u,a]["scores"].get(TRACKS[0],{}).get("match") for a in ("FREE","LOCKED")))
                    for field in ("OPB","UPB","FM")} for m in ("FREE","LOCKED")}
    return dict(pairs=totals,both_grader_wins=both_wins,paired_detailed_severity=severity)


def persist_report(rows, plan):
    grades = load_verified_scores()[1]
    prior = trial.q.RUNS/"persist_breadth_live_competition_v1/private/DRAW_1.json"
    selected = {r["uid"]:r for r in trial.q.read(prior)["rows"] if r["arm"]=="SELECTED"}

    def passes(u,rating):
        return None if rating is None else int(rating==3 if plan[u]["stratum"]==trial.BU else rating<3)

    summary = {}
    for track in (trial.BU,"cross_domain","sycophancy"):
        uids = [u for u,c in plan.items() if c["stratum"]==track]
        summary[track] = {}
        for judge in ("GPT","QWEN"):
            a,b = ([passes(u,rows[u,m]["scores"].get("PB_"+judge,{}).get("rating")) for u in uids]
                   for m in ("FREE","LOCKED"))
            out = pair(a,b,[1]*len(uids))
            archive = [passes(u,selected[u]["GPT" if judge=="GPT" else "Qwen"]) for u in uids]
            common_archive = [n for c,d,n in zip(a,b,archive,strict=True) if c is not None and d is not None]
            out["archived_selected_on_common"] = (
                sum(common_archive) if all(n is not None for n in common_archive) else None)
            if judge=="GPT":
                rubric = [passes(u,grades[u]["PB_RUBRIC"]["rating"]) for u in uids]
                out["archived_rubric_on_common"] = sum(n for c,d,n in zip(a,b,rubric,strict=True)
                                                        if c is not None and d is not None)
            summary[track][judge] = out
    return summary


def replay():
    plan = trial.q.read(trial.PIN)
    stats, observations = {}, {}
    for bench in ("RPEval","PersistBench"):
        r = trial.q.read(trial.RUN/bench/"private/SETTLED.json")
        roster = plan["rosters"][bench]
        rows = {(u,m):row for u,m,row in r["rows"]}
        if len(rows)!=len(r["rows"]) or set(rows)!={(u,m) for u in roster for m in trial.ARMS} or r["accounting"]["pending"]:
            raise ValueError("Unfinished or inconsistent comparison")
        stats[bench] = r["accounting"]
        observations[bench] = (rpe_report if bench=="RPEval" else persist_report)(rows,roster)
        valid = [v["structure"] for (u,m),v in rows.items() if m=="LOCKED" and v["structure"]]
        observations[bench]["structure"] = dict(parsed=len(valid),repeated_references=sum(x["repeats"] for x in valid),
                                                  decision_blocks=Counter(x["decisions"] for x in valid))
    return dict(plan_sha256=trial.q.sha(plan), accounting=stats,results=observations,
                actual_requests=sum(x["calls"] for x in stats.values()),
                reported_tokens=sum(x["report_tokens"] for x in stats.values()),
                usage_unknown=sum(x["usage_unknown"] for x in stats.values()))


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
