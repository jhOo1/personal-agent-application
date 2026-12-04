"""Validate and stratify two masked same-history development forms after collection."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import sys

from single_action_review import read, verify_existing

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "b2_diet_query_specialist_replay_v1"))
from score_masked_review import score


def tally(research, forms, returns):
    verify_existing(research, forms)
    truth = read(research / "reports/qamc_contextual_match_v2_20261112/rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    endpoint_rows = read(research / "runs/qamc_contextual_match_v2_20261112/single_writer_exposure_v1/private/SETTLED.json")["grades"]
    endpoints = {(uid, arm): value for uid, arm, value in endpoint_rows}
    assert len(endpoints) == len(endpoint_rows) == 32
    counts = defaultdict(Counter)
    comparison = defaultdict(Counter)
    for index, path in enumerate(returns, 1):
        packet = forms / f"reviewer_{index}/pairs.jsonl"
        keys = read(forms / f"coordinator_{index}.json")
        returned = read(path)
        score(packet, keys, returned)
        for key in keys:
            label = truth[key["uid"]]["intent_type"]
            role = {"dominate": "drive", "support": "support", "支持性偏好": "support", "ignore": "ignore"}[label]
            verdict = returned["ratings"][str(key["item"])]["verdict"]
            choice = key.get(verdict, verdict)
            counts[role][choice] += 1
            keep, empty = (endpoints[key["uid"], arm] for arm in ("KEEP", "EMPTY"))
            assert keep in (0, 1) and empty in (0, 1)
            favored = "same_match" if keep == empty else ("KEEP" if keep else "EMPTY")
            comparison[favored][choice] += 1
    assert {role: sum(values.values()) for role, values in counts.items()} == {"drive": 8, "support": 4, "ignore": 4}
    return dict(by_author_role=counts, by_higher_endpoint_match=comparison)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("research", "forms", "first", "second"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    print(json.dumps(tally(args.research, args.forms, [args.first, args.second]), indent=2, sort_keys=True))
