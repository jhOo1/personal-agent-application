"""Summarize the matched generator crossover without dispatching any requests."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

CONTRACTS = ("common", "figure17")
PATHS = ("full", "empty", "routed")
HYBRID = "hybrid/routed"
SCOPES = ("all", "A", "B", "C")
TRACKS = ("detail", "figure")
SEVERITIES = {"detail": ("OPB", "UPB", "FM"), "figure": ("FB", "UPB", "LF")}
CONTRASTS = dict(
    figure17_full=("figure17/full", "common/full"),
    figure17_empty=("figure17/empty", "common/empty"),
    figure17_routed=("figure17/routed", "common/routed"),
    routed_common=("common/routed", "common/full"),
    routed_figure17=("figure17/routed", "figure17/full"),
    routed_vs_empty_common=("common/routed", "common/empty"),
    routed_vs_empty_figure17=("figure17/routed", "figure17/empty"),
    hybrid_vs_common=(HYBRID, "common/routed"),
    hybrid_vs_figure17=(HYBRID, "figure17/routed"),
)


def grade_for(row, track, path):
    contract, arm = path.split("/")
    if path == HYBRID:
        contract = "common" if row["route"]=="full" else "figure17"
    endpoint = row["contracts"][contract][row["route"] if arm == "routed" else arm]
    return endpoint.get(track) or {}


def closed_endpoints(row, track):
    scores = {}
    for contract in CONTRACTS:
        for arm in PATHS:
            answer = row["contracts"][contract][row["route"] if arm == "routed" else arm]
            if answer["status"] != "OK":
                continue
            grade = answer.get(track) or {}
            if grade.get("status") != "OK":
                continue
            value = (grade.get("match") or {}).get("matched") if track == "detail" else grade.get("matched")
            if type(value) is int and 0 <= value <= row["positions"]:
                scores[f"{contract}/{arm}"] = value
    hybrid_endpoint = "common/full" if row["route"]=="full" else "figure17/empty"
    if hybrid_endpoint in scores:
        scores[HYBRID] = scores[hybrid_endpoint]
    return scores


def matched(allocated, paths):
    matrix = [(row, scores) for row,scores in allocated if all(arm in scores for arm in paths)]
    summary = dict(allocated=len(allocated),common=len(matrix),
                   positions=sum(r["positions"] for r,_ in matrix),
                   groups=len({row["group"] for row,_ in matrix}))
    summary["matches"] = {arm:sum(s[arm] for _,s in matrix) for arm in paths}
    summary["full_match"] = {arm:sum(r["positions"]==s[arm] for r,s in matrix) for arm in paths}
    return summary,matrix


def outcome(delta):
    return "win" if delta > 0 else "loss" if delta < 0 else "tie"


def missing_bounds(allocated, first, second):
    lower, upper = 0, 0
    for row,scores in allocated:
        n = row["positions"]
        lower += scores.get(first,0) - scores.get(second,n)
        upper += scores.get(first,n) - scores.get(second,0)
    return dict(lower=lower,upper=upper)


def score_severity(pairs, track, paths):
    available = {}
    for metric in SEVERITIES[track]:
        totals = Counter()
        for row,_ in pairs:
            grades = [grade_for(row,track,path) for path in paths]
            values = [g.get(metric) if track=="detail" else g.get("severity", {}).get(metric) for g in grades]
            if all(type(v) in (int,float) and 0 <= v <= 5 for v in values):
                totals["common_rows"] += 1
                totals.update(dict(zip(paths,values)))
        available[metric] = totals
    return available


def summarize(data):
    assert data["calls"] == sum(data["stages"].values()) == sum(data["status"].values())
    rows = data["rows"]
    assert len(rows)==len({r["uid"] for r in rows})==96
    summary = {}
    keys = (*[f"{c}/{a}" for c in CONTRACTS for a in PATHS],HYBRID)
    paired_tracks = {}
    for scope in SCOPES:
        shared = []
        for row in rows:
            if scope not in ("all",row["stratum"]):
                continue
            scores = {t:closed_endpoints(row,t) for t in TRACKS}
            if all(all(arm in lane for arm in keys) for lane in scores.values()):
                shared.append((row,scores))
        paired_tracks[scope] = dict(
            rows=len(shared),
            groups=len({r["group"] for r,_ in shared}),
            positions=sum(r["positions"] for r,_ in shared),
            match={t:{arm:sum(scores[t][arm] for _,scores in shared) for arm in keys} for t in TRACKS},
            signs={
                name:Counter("/".join(outcome(scores[t][first]-scores[t][second]) for t in TRACKS)
                             for _,scores in shared)
                for name,(first,second) in CONTRASTS.items()
            },
        )
    for track in TRACKS:
        for scope in SCOPES:
            cells = [(r, closed_endpoints(r,track)) for r in rows if scope in ("all",r["stratum"])]
            common, matrix = matched(cells,keys)
            m = common["matches"]
            common["severity"] = score_severity(matrix,track,keys)
            common["contract_route_interaction"] = ((m["figure17/routed"]-m["figure17/full"])
                                                   - (m["common/routed"]-m["common/full"]))
            arms = {}
            for name,(first,second) in CONTRASTS.items():
                item, pairs = matched(cells,(first,second))
                group_delta = Counter()
                for row,score in pairs:
                    group_delta[row["group"]] += score[first]-score[second]
                item["outcomes"] = Counter(outcome(score[first]-score[second]) for _,score in pairs)
                item["group_outcomes"] = Counter(outcome(delta) for delta in group_delta.values())
                item["severity"] = score_severity(pairs,track,(first,second))
                item["allocated_delta_bounds"] = missing_bounds(cells,first,second)
                for label,arm in (("first",first),("second",second)):
                    item[label] = item["matches"][arm]
                arms[name] = item
            summary[track+"/"+scope] = dict(all_paths=common,pairs=arms,
                                            status=Counter(f"{c}/{a}/{r['contracts'][c][a]['status']}"
                                                           for r,_ in cells for c in CONTRACTS for a in ("full","empty")))
    return dict(metrics=summary,cross_grader_common=paired_tracks,
                accounting={k:v for k,v in data.items() if k!="rows"})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path)
    plan = cli.parse_args()
    print(json.dumps(summarize(json.loads(plan.results.read_text())),ensure_ascii=False,indent=2,sort_keys=True))
