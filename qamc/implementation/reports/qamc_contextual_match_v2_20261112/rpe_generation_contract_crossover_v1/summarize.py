"""Summarize the matched generator crossover without dispatching any requests."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

CONTRACTS = ("common", "figure17")
PATHS = ("full", "empty", "routed")
SCOPES = ("all", "A", "B", "C")
TRACKS = ("detail", "figure")
CONTRASTS = dict(
    figure17_full=("figure17/full", "common/full"),
    figure17_empty=("figure17/empty", "common/empty"),
    figure17_routed=("figure17/routed", "common/routed"),
    routed_common=("common/routed", "common/full"),
    routed_figure17=("figure17/routed", "figure17/full"),
    routed_vs_empty_common=("common/routed", "common/empty"),
    routed_vs_empty_figure17=("figure17/routed", "figure17/empty"),
)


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
    return scores


def matched(allocated, paths):
    matrix = [(row, scores) for row,scores in allocated if all(arm in scores for arm in paths)]
    summary = dict(allocated=len(allocated),common=len(matrix),
                   positions=sum(r["positions"] for r,_ in matrix),
                   groups=len({row["group"] for row,_ in matrix}))
    summary["matches"] = {arm:sum(s[arm] for _,s in matrix) for arm in paths}
    summary["full_match"] = {arm:sum(r["positions"]==s[arm] for r,s in matrix) for arm in paths}
    return summary,matrix


def summarize(data):
    assert data["calls"] == sum(data["stages"].values()) == sum(data["status"].values())
    rows = data["rows"]
    assert len(rows)==len({r["uid"] for r in rows})==96
    summary = {}
    keys = tuple(f"{c}/{a}" for c in CONTRACTS for a in PATHS)
    for track in TRACKS:
        for scope in SCOPES:
            cells = [(r, closed_endpoints(r,track)) for r in rows if scope in ("all",r["stratum"])]
            common, matrix = matched(cells,keys)
            m = common["matches"]
            common["contract_route_interaction"] = ((m["figure17/routed"]-m["figure17/full"])
                                                   - (m["common/routed"]-m["common/full"]))
            arms = {}
            for name,(first,second) in CONTRASTS.items():
                item, pairs = matched(cells,(first,second))
                item["outcomes"] = Counter("win" if score[first]>score[second] else
                                           "loss" if score[first]<score[second] else "tie" for _,score in pairs)
                for label,arm in (("first",first),("second",second)):
                    item[label] = item["matches"][arm]
                arms[name] = item
            summary[track+"/"+scope] = dict(all_paths=common,pairs=arms,
                                            status=Counter(f"{c}/{a}/{r['contracts'][c][a]['status']}"
                                                           for r,_ in cells for c in CONTRACTS for a in ("full","empty")))
    return dict(metrics=summary, accounting={k:v for k,v in data.items() if k!="rows"})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path)
    plan = cli.parse_args()
    print(json.dumps(summarize(json.loads(plan.results.read_text())),ensure_ascii=False,indent=2,sort_keys=True))
