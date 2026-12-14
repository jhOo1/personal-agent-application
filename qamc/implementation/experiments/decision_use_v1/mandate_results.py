"""Replay stable and unstable mandate decisions on the paired, graded writer grid."""
from argparse import ArgumentParser
from pathlib import Path
import json

from authority_results import ADVICE, baseline
from confirmation_results import passed, TRACKS, require
from support_results import load
import soft_results

LOCK = "635b18a895e69badc7e59a1735a73bfbe0f1062c68c4a610831463e99ac2212e"
READERS = ("related", "rank")


def check(data, grid):
    require(data["version"] == LOCK and set(data["groups"]) == set(map(str, range(77))),
            "Changed reader experiment")
    by_case = {}
    for k, group in data["groups"].items():
        require(group["dense"] and set(group["labels"]) == set(READERS), "Incomplete comparison")
        for decisions in group["labels"].values():
            require(len(decisions) == 2 and all(type(v) is bool for v in decisions), "Unreadable label")
        for case, dense in group["dense"].items():
            require(case not in by_case and type(dense) is bool and dense == (case in grid),
                    "Misaligned case")
            by_case[case] = k
    require(len(by_case) == 101 and set(by_case) >= set(grid) and
            len({by_case[c] for c in grid}) == 31, "Missing inputs")
    require(len({by_case[c] for c in grid if c.startswith("rp_")}) == 1, "Mixed advice requests")
    return by_case


def report(data):
    prior = load("soft")
    grid = prior["changes"]
    reference = soft_results.report(prior)["results"]
    by_case = check(data, grid)
    groups = data["groups"]
    track, _, parent, _, _, _ = baseline()
    rp = {r["label"]: r["scores"]["support"] for r in load("advice_retest")["rows"]}

    def read(choices):
        pb, advice = {i: list(v) for i, v in parent.items()}, dict(rp)
        for label, row in grid.items():
            x = row["scores"]["repeat" if choices[by_case[label]] else "none"]
            if label.startswith("rp_"):
                advice[label[3:]] = x
            else:
                i, k = map(int, label.split("-"))
                pb[i][k] = x
        return dict(persist=[sum(passed(t, pb[i]) for i in track if track[i] == t) for t in TRACKS],
                    advice={f: sum(r[f] for r in advice.values()) for f in ADVICE})

    out = {}
    for arm in ("repeat", "none"):
        out[arm] = read({k: arm == "repeat" for k in groups})
        require(all(out[arm][key] == reference[arm][key] for key in out[arm]), "Grid mismatch")
    dense = {by_case[c] for c in grid}
    stability = {}
    for reader in READERS:
        answers = {k: g["labels"][reader] for k, g in groups.items()}
        stability[reader] = dict(positive=[sum(v[r] for v in answers.values()) for r in (0, 1)],
                                 positive_dense=[sum(answers[k][r] for k in dense) for r in (0, 1)],
                                 changed=sum(a != b for a, b in answers.values()),
                                 changed_dense=sum(answers[k][0] != answers[k][1] for k in dense))
        out[reader] = [read({k: v[r] for k, v in answers.items()}) for r in (0, 1)]
    base = out["repeat"]
    screen = all(a["advice"]["Micro"] > max(base["advice"]["Micro"], b["advice"]["Micro"])
                 and a["advice"]["Macro"] >= base["advice"]["Macro"]
                 and all(v >= w for v, w in zip(a["persist"], base["persist"], strict=True))
                 for a, b in zip(out["rank"], out["related"], strict=True))
    return dict(results=out, stability=stability, screen=screen)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == result, "Summary mismatch")
    print(result)
