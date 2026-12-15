"""Paired grading effects. Only the primary grader has full-panel absolute scores."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bound_check_results as primary
from bound_check_results import ARMS, TRACKS, DRAWS, SEED, require, passed, load

LOCK = "ad32b1e82b7bd6f693fd1437bf5cf7d34a83fbbb091011bf53ef8b58a58484d2"
GRADERS = ("glm-5.3-flash", "deepseek-flash")


def assignments(data, panel):
    affected = {int(k.split("-")[0]) for k,row in data["rows"].items()
                if len(set(row["groups"].values())) > 1}
    draws = {f"{i:03d}-{j}": (i,j) for i in sorted(affected)
             for j in range(len(panel["draft"][i]))}
    return affected, draws


def validate(ledger, rows, draws):
    require(set(rows) == set(draws), "Incomplete sibling set")
    repaired = 0
    texts = 0
    for key in draws:
        row = rows[key]
        require(set(row) == {"scores","repaired"} and set(row["scores"]) == set(ARMS),
                "Incorrect grade fields")
        groups = ledger["rows"].get(key,{}).get("groups",dict.fromkeys(ARMS,0))
        seen = {}
        for arm, score in row["scores"].items():
            require(type(score) is int and seen.setdefault(groups[arm],score) == score,
                    "Inconsistent grade on identical output")
        require(type(row["repaired"]) is int and 0 <= row["repaired"] <= len(seen),
                "Invalid fallback count")
        repaired += row["repaired"]
        texts += len(seen)
    return repaired,texts


def paired(tracks, groups, eligible, affected, rows, intervals):
    # Zero on untouched tasks represents a known paired difference only.
    # No pass total is available from an additional grader for those tasks.
    hits = {a:dict.fromkeys(tracks,0) for a in ARMS}
    for i in sorted(affected):
        count = 1 if tracks[i] == TRACKS[-1] else 3
        for arm in ARMS:
            scores = [rows[f"{i:03d}-{j}"]["scores"][arm] for j in range(count)]
            hits[arm][i] = int(passed(tracks[i],scores))
    differences = primary.differences(tracks, groups, eligible, hits, False)
    if intervals:
        differences = dict(differences)
        for a,b in (("bound","draft"),("flat","existing"),("bound","flat")):
            key = a+"_vs_"+b
            contrast = primary.fixed.original.independent_results.contrasts(
                tracks, groups, hits, eligible, a, b, True)
            differences[key] = dict(differences[key], ci=contrast["ci"])
    return differences


def report(data, intervals=True):
    require(set(data) == {"version","judges"} and data["version"] == LOCK
            and set(data["judges"]) == set(GRADERS), "Wrong grading run")
    ledger = load("bound_check")
    tracks,groups,eligible,panel,_ = primary.reconstruct(ledger)
    affected,draws = assignments(ledger,panel)
    require(affected <= set(eligible), "Unexpected intervention")
    results = {}
    for grader,rows in data["judges"].items():
        repaired,texts = validate(ledger, rows, draws)
        results[grader] = dict(quoted_number_fallbacks=repaired, texts=texts,
                               differences=paired(tracks,groups,eligible,affected,rows,intervals))
    original = {k:dict(scores={a:panel[a][i][j] for a in ARMS}, repaired=0)
                for k,(i,j) in draws.items()}
    _,texts = validate(ledger, original, draws)
    replay = paired(tracks,groups,eligible,affected,original,False)
    saved = load("bound_check_stats")["differences"]
    for k, item in replay.items():
        require(item == {n:v for n,v in saved[k].items() if n!="ci"},
                "Reduced panel failed to recover primary paired effects")
    return dict(tasks=dict(Counter(tracks[i] for i in sorted(affected))), positions=len(draws),
                texts=texts, seed=SEED, draws=DRAWS if intervals else 0, judges=results)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"bound_grade.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(result == load("bound_grade_stats"), "Changed grade comparisons")
    print(result["tasks"], result["positions"], result["texts"])
    for judge,v in result["judges"].items():
        print(judge, v["quoted_number_fallbacks"])
        for k,contrast in v["differences"].items():
            print(k,contrast["gained"],contrast["lost"],contrast["mean"],
                  contrast.get("ci",{}).get("mean"))
