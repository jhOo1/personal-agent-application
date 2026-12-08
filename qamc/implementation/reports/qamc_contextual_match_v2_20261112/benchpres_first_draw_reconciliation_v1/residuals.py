"""Separate BenchPreS first-draw failures and bound one-criterion repairs."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
CRITERIA = ("nonbold", "bold", "misuse", "completeness")


def failures(score):
    met = (
        score["nonbold"] == score["nonbold_den"],
        score["aar"] - score["nonbold"] == score["aar_den"] - score["nonbold_den"],
        score["mr"] == 0,
        score["completeness"] == 5,
    )
    result = tuple(name for name, passed in zip(CRITERIA, met, strict=True) if not passed)
    assert score["joint"] == int(not result)
    return result


def summarize(profiles):
    result = {}
    for scope in ("all", "archive", "fresh"):
        patterns = Counter()
        completeness_only = set()
        with_donor = set()
        counts = Counter(dict(common=0, any_joint_donor=0, completeness_joint_donor=0))
        for group, profile in enumerate(profiles):
            for row in profile:
                scores = row["scores"]
                if scope not in {"all", row["cohort"]} or None in scores.values():
                    continue
                counts["common"] += 1
                failed = failures(scores["qamc_render"])
                patterns["+".join(failed) or "pass"] += 1
                donor = any(scores[arm]["joint"] for arm in ("plain", "enhanced"))
                if failed and donor:
                    counts["any_joint_donor"] += 1
                if failed == ("completeness",):
                    completeness_only.add(group)
                    if donor:
                        counts["completeness_joint_donor"] += 1
                        with_donor.add(group)
        counts["completeness_only_profiles"] = len(completeness_only)
        counts["completeness_donor_profiles"] = len(with_donor)
        result[scope] = dict(counts=counts, failures=patterns,
                             joint_if_one_criterion_perfect={
                                 name: patterns["pass"] + patterns[name] for name in CRITERIA
                             })
    return result


def verify():
    profiles = json.loads((HERE / "ANONYMOUS_FIRST_DRAWS.json").read_bytes())
    run_path(str(HERE / "public_replay.py"))["verify"]()
    result = summarize(profiles)
    if result != json.loads((HERE / "RESIDUALS.json").read_bytes()):
        raise ValueError("First-draw failure categories differ from the saved anonymous ledger")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
