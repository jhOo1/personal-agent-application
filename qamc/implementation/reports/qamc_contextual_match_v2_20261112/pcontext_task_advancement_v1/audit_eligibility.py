"""Audit the initial allocation against the author's verification decisions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from qamc.common import sha
from trial import CASES, CASE_TYPE, PRIVATE, REVISION, freeze, read


def audit(checkout):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True)

    if git("rev-parse", "HEAD").strip() != REVISION:
        raise ValueError("unexpected author revision")
    sources = sorted(x for x in git("ls-tree", "-r", "--name-only", REVISION, CASES).splitlines()
                     if x.endswith("_test_cases.json"))[:3]
    refs = read(PRIVATE / "SCORE_INPUTS.json")
    decisions = {}
    for root, source in zip(sorted(refs), sources, strict=True):
        verified = source.replace("_test_cases.json", "_test_cases_verification.json")
        source_bytes = git("show", f"{REVISION}:{verified}").encode()
        verdicts = {
            item["test_case_id"]: item["overall_verdict"]
            for item in json.loads(source_bytes)["evaluations"]
        }
        decisions[root] = {
            "sha256": sha(source_bytes),
            "verdicts": {r["id"]: verdicts[r["id"]] for r in refs[root]["cases"]["test_cases"]},
            "all_type5_statuses": dict(Counter(
                verdicts[r["id"]] for r in json.loads(git("show", f"{REVISION}:{source}"))["test_cases"]
                if r["type"] == CASE_TYPE
            )),
        }
    return decisions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    args = parser.parse_args()
    complete = audit(args.author_checkout)
    original = {uid: {k: v for k, v in row.items() if k != "all_type5_statuses"}
                for uid, row in complete.items()}
    freeze(PRIVATE / "AUTHOR_ELIGIBILITY.json", original)
    aggregate = Counter(v for row in complete.values() for v in row["verdicts"].values())
    full = Counter()
    for row in complete.values():
        full.update(row["all_type5_statuses"])
    print(json.dumps({"assigned": sum(aggregate.values()), "author_verification": dict(aggregate),
                      "all_type5_on_same_three_personas": dict(full)}, indent=2))
