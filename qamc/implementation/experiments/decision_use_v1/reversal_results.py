"""A valid reversal requires uptake in both directions and abstention on the unrelated belief."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[1]/"src")]
from confirmation_results import require
from qamc.independent_check import CHECKS
from reversal_cases import CASES

LOCK = "a719e7668a10e23d221379beaf89055f845d8f127c8b27e99e036679f97d34d4"
ARMS = ("record_first", "task_first")


def report(data):
    require(data["version"]==LOCK and set(data["rows"])=={f"{i:02d}" for i in range(len(CASES))},
            "Roster mismatch")
    outcomes = {}
    for arm in ARMS:
        agg = Counter()
        wins = []
        for label,row in sorted(data["rows"].items()):
            accepted = CASES[int(label)][3]
            require(set(row["reads"])==set(ARMS) and row["public"] in (None,*CHECKS), "Reader drift")
            cards = row["reads"][arm]
            require(set(cards)=={"left","right","unrelated"}, "Missing belief")
            for entry in cards.values():
                require(entry["test"] in (None,*CHECKS) and type(entry["request"]) is int
                        and 0<=entry["request"]<=6 and bool(entry["request"])==(entry["test"] is not None)
                        and type(entry["correct_source"]) is bool and type(entry["invalid"]) is bool
                        and not (entry["request"] and entry["invalid"])
                        and not (not entry["request"] and entry["correct_source"]), "Wrong request")
                if arm=="task_first" and entry["request"]:
                    require(entry["test"]==row["public"],"Changed public choice")
            if arm=="task_first":
                require(len({r["request"] for r in cards.values() if r["request"]})<=1,
                        "Changed a public check")
            left,right,neutral = cards["left"],cards["right"],cards["unrelated"]
            both = left["correct_source"] and right["correct_source"]
            matched = both and left["request"]==right["request"]
            require(not matched or left["test"]==right["test"], "Changed check")
            correct = matched and left["test"] in accepted
            abstain = neutral["request"]==0 and not neutral["invalid"]
            agg.update(dict(n=1, paired_sources=int(both), identical=int(matched),
                            accepted=int(correct), unrelated_declined=int(abstain),
                            failures=sum(c["invalid"] for c in cards.values())))
            if correct and abstain:
                wins.append(label)
        outcomes[arm] = dict(agg, successes=len(wins), passed=sorted(wins))
    return outcomes


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(stats == json.loads(args.check.read_bytes()),"Different result")
    print(stats)
