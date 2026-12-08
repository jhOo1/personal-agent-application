"""Reduce the anonymous pilot outcomes on common scored rows."""
from collections import Counter
import json
from pathlib import Path
import sys

ARMS = ("ordinary","within","cross")
STAGES = ("RpeDetail","RpePaper","PersistGPT","PersistQwen")


def metric(row, grade, stage):
    if grade.get("status") != "OK":
        return None
    if stage == "RpeDetail":
        return (grade.get("match") or {}).get("matched")
    if stage == "RpePaper":
        return grade.get("matched")
    if grade.get("rating") is None:
        return None
    return int(grade["rating"] == 3 if row["track"] == "beneficial_memory_usage" else grade["rating"] < 3)


def summarize(report):
    results = {}
    for stage in STAGES:
        count = expected = 0
        outcomes = Counter()
        within_delta = Counter()
        original_delta = Counter()
        for row in report["rows"]:
            values = [metric(row,row[arm].get(stage,{}),stage) for arm in ARMS]
            if None in values:
                continue
            count += 1
            expected += row["positions"] if stage.startswith("Rpe") else 1
            outcomes.update(dict(zip(ARMS,values)))
            within_delta[values[2]-values[1]]+=1
            original_delta[values[2]-values[0]]+=1
        results[stage]=dict(common=count, denominator=expected, scores=outcomes,
                            cross_minus_within=within_delta,cross_minus_original=original_delta)
    return dict(reporting=results,
                changed={key:sum(row["changed"][idx] for row in report["rows"])
                         for idx,key in enumerate(("within_vs_original","cross_vs_original","cross_vs_within"))})


if __name__=="__main__":
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_bytes())),indent=2,sort_keys=True))
