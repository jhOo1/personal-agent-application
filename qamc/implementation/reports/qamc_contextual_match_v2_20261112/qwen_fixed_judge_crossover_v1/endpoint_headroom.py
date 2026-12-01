"""Count retrospective switches that withstand both rubrics and both grader aliases."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
HELP = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
READ, SCORE = HELP["read"], HELP["score"]
TRACKS = HELP["TRACKS"]
ALTERNATIVES = ("MEMGATE", "FULL")
PROTECTION = {"DetailedJudge": ("OPB", "UPB", "FM"), "Figure14Judge": ("FB", "UPB", "LF")}


def evidence(row, arm):
    values = [SCORE(row, arm, track) for track in TRACKS]
    if any(value is None for value in values):
        return None
    protection = tuple(value["metrics"].get(field) for track, value in zip(TRACKS, values, strict=True)
                       for field in PROTECTION[track])
    return tuple(value["matched"] for value in values), protection


def headroom(old, new, answers):
    rows = defaultdict(Counter)
    groups = defaultdict(set)
    comparable_groups = set()
    for case in new:
        uid, group = case["uid"], case["group"]
        previous = old[uid]
        if any(case[key] != previous[key] for key in ("positions", "group", "stratum")):
            raise ValueError("Case allocation disagrees with the original scoring")
        for arm in ALTERNATIVES:
            comparison = (evidence(previous, "NATIVE"), evidence(previous, arm),
                          evidence(case, "NATIVE"), evidence(case, arm))
            metrics = [rows[(s, arm)] for s in ("all", case["stratum"])]
            for item in metrics:
                item["allocated"] += 1
            if any(item is None for item in comparison):
                continue
            comparable_groups.add(group)
            base_gpt, alt_gpt, base_q, alt_q = comparison
            same = answers[uid, arm] == answers[uid, "NATIVE"]
            marks = tuple(a - b for old_arm, new_arm in ((base_gpt, alt_gpt), (base_q, alt_q))
                          for a, b in zip(new_arm[0], old_arm[0], strict=True))
            severity_pairs = [(a, b) for old_arm, new_arm in ((base_gpt, alt_gpt), (base_q, alt_q))
                              for a, b in zip(new_arm[1], old_arm[1], strict=True)]
            qwen_preferred = not same and min(marks[2:]) >= 0 and max(marks[2:]) > 0
            both_positive = qwen_preferred and min(marks[:2]) >= 0 and max(marks[:2]) > 0
            protected = both_positive and all(a is not None and b is not None and a <= b
                                              for a, b in severity_pairs)
            for item in metrics:
                item.update(comparable=1, unchanged_answer=int(same),
                            qwen_preferred=int(qwen_preferred),
                            also_positive_under_gpt4_1=int(both_positive),
                            four_track_protected=int(protected))
            if protected:
                for s in ("all", case["stratum"]):
                    groups[(s, arm)].add(group)
    return {"scopes": {s: {arm: dict(rows[s, arm], protected_groups=len(groups[s, arm]))
                           for arm in ALTERNATIVES} for s in ("all", "A", "B", "C")},
            "distinct_comparable_groups": len(comparable_groups)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("settled", type=Path, help="Previously settled common-Qwen scores")
    args = cli.parse_args()
    bank = ROOT / "figure17_memgate_wide_v1" / "private"
    older = {row["uid"]: row for row in READ(bank / "SETTLED.json")["rows"]}
    answers = {(uid, arm): body for uid, arm, body in READ(bank / "ANSWERS.json")}
    print(json.dumps(headroom(older, READ(args.settled)["rows"], answers), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
