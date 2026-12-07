"""Diagnose the matched four-way result using the pre-existing attribute taxonomy."""
from collections import Counter, defaultdict
from pathlib import Path
import sys
import json

from settle import here, metrics, read
from attribute_contrasts import category


def compare(repo):
    root = repo / "runs" / here.parent.name
    cases = defaultdict(dict)
    for directory in ("selectivity_withdrawal_v1", "selectivity_name_only_control_v1", here.name):
        for row in read(root / directory / "private/SETTLED.json")["rows"]:
            if metrics(row) is not None:
                cases[row["uid"]][row["method"]] = row["score"]
    attributes = defaultdict(Counter)
    reduced = Counter()
    nonformat_gains = Counter()
    paired = 0
    for arms in cases.values():
        if len(arms) != 4:
            continue
        paired += 1
        observed = []
        for arm in ("EMPTY", "WITHDRAW"):
            score = arms[arm]
            labels = {(d["preference"], d["appropriate"]): d["label"] == "follow"
                      for d in score["decisions"]}
            assert len(labels) == len(score["decisions"])
            passed = score["task_completeness"] == 5 and all(
                used == appropriate for (pref, appropriate), used in labels.items()
                if category(pref) == "other")
            observed.append((labels, passed))
        (empty, old_pass), (selected, new_pass) = observed
        assert empty.keys() == selected.keys()
        reduced[f"{int(old_pass)}{int(new_pass)}"] += 1
        for key in empty:
            pref, appropriate = key
            if appropriate:
                if category(pref) == "other" and selected[key] and not empty[key]:
                    description = pref.lower()
                    if "neutral perspective" in description:
                        nonformat_gains["neutral perspective"] += 1
                    elif "concise" in description or "short, simple" in description:
                        nonformat_gains["brevity"] += 1
                    else:
                        nonformat_gains["other"] += 1
                attributes[category(pref)][f"{int(empty[key])}{int(selected[key])}"] += 1
    assert paired == read(here / "RESULTS.json")["common"]
    return dict(paired=paired, order=["EMPTY","WITHDRAW"], appropriate=attributes, nonformat_gains=nonformat_gains,
                joint_ignoring_nickname_and_typography=reduced)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2, sort_keys=True))
