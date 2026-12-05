"""Decode the two disjoint model-review forms and cross with archived development grades."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def summarize(research, packets, returns):
    base = "qamc_contextual_match_v2_20261112"
    rows = json.loads((research / "reports" / base / "rpeval_reserved_development_v1/RESULT_ROWS.json").read_bytes())
    labels = {r["uid"]: r["author_label"] for r in rows if r["method"] == "RPR_PAPER_FULL"}
    assert len(labels) == 16 and all("/reserve_dev_v1/" in uid for uid in labels)
    validator = Path(__file__).resolve().parents[1] / "b2_diet_query_specialist_replay_v1/score_masked_review.py"
    score = run_path(str(validator))["score"]
    rankings = defaultdict(Counter)
    grade_comparison = defaultdict(Counter)
    graders = {}
    for name, run in (("Qwen", "single_development_frozen_system_v2"), ("GPT-4.1", "single_development_fixed_second_grader_v1")):
        ledger = json.loads((research / "runs" / base / run / "private/SETTLED.json").read_bytes())
        graders[name] = {(uid, method): v for uid, method, v in ledger["scores"]}
    seen = set()
    with TemporaryDirectory() as work:
        packet = Path(work) / "pairs.jsonl"
        for index, path in enumerate(returns, 1):
            with ZipFile(packets / "reviewers" / f"reviewer_{index}.zip") as z:
                packet.write_bytes(z.read("pairs.jsonl"))
            key = json.loads((packets / "coordinator" / f"coordinator_{index}.json").read_bytes())
            returned = json.loads(path.read_bytes())
            score(packet, key, returned)
            for row in key:
                uid = row["uid"]
                assert uid not in seen
                seen.add(uid)
                verdict = returned["ratings"][str(row["item"])]["verdict"]
                preference = row[verdict] if verdict in ("X", "Y") else verdict
                rankings[labels[uid]][preference] += 1
                for name, grades in graders.items():
                    a, b = (grades.get((uid, m)) for m in ("QAMC", "RP"))
                    direction = "missing" if a is None or b is None else ("tie" if a == b else ("QAMC-P" if a > b else "RP"))
                    grade_comparison[(labels[uid], name)][f"{direction} / {preference}"] += 1
    assert len(seen) == 14
    return {"allocated": dict(Counter(labels.values())), "reviewed": rankings,
            "benchmark_grade_direction / action_preference": {f"{role} {judge}": counts for (role, judge), counts in grade_comparison.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("packets", type=Path)
    parser.add_argument("returns", nargs=2, type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.research, args.packets, args.returns), indent=2, sort_keys=True))
