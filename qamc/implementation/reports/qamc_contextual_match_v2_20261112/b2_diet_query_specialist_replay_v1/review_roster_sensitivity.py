"""Exact one-pair-per-source selection sensitivity on eligible exposed review pairs."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
from all_pair_transfer import HERE, analyze, rows, verdict
from cross_history_review import priority


def summarize(cards_path, original_key):
    cards = json.loads(cards_path.read_bytes())["cards"]
    rpe = sorted(u for u, c in cards.items() if c["domain"] == "RPEval")
    public = json.loads((HERE.parent / "b2_same_task_delivery_v1/PAIRED_ROWS.json").read_bytes())
    assert len(rpe) == len(public) == 151
    index = {u:(r["family"], r["input_group"]) for u,r in zip(rpe, public)}
    multiplicity = Counter(index.values())
    own = {(r["task"], r["task_history"]):r for r in rows("QWEN_WRITER_CORRECTION.json")["rows"]}
    crossed = {}
    analyze(crossed)
    groups = defaultdict(list)
    home_assignments = set()
    for item in json.loads(original_key.read_bytes()):
        uid = item["uid"]
        if item["missing"] or cards[uid]["stratum"] != "contains_C":
            continue
        f, h = index[uid]
        record = own[f,h]
        assert record["intervened"] and multiplicity[f,h] == 1
        empty = verdict(record["scores"]["EMPTY"], record["positions"])
        for alt in rpe:
            if cards[alt]["stratum"] != "all_A" or cards[alt]["task"] != cards[uid]["task"] or cards[alt]["sources"] == cards[uid]["sources"]:
                continue
            af,a = index[alt]
            assert af == f and multiplicity[af,a] == 1
            shared = crossed[f,a,h]
            confirmed = int(empty == "fail" and shared == "pass")
            possible = int(empty != "pass" and shared != "fail")
            if confirmed:
                home_assignments.add(uid)
            groups[cards[uid]["group"]].append((priority("cross-history-v1",uid,alt), confirmed, possible))
    assert len(groups) == 24 and sum(map(len,groups.values())) == 72
    totals = [sum(x[j] for pairs in groups.values() for x in pairs) for j in (1,2)]
    allocated = [sum(min(pairs)[j] for pairs in groups.values()) for j in (1,2)]
    weights = [sum(Fraction(sum(x[j] for x in pairs),len(pairs)) for pairs in groups.values())
               for j in (1,2)]
    return dict(eligible_pairs=72, source_groups=24, confirmed_possible=totals,
                frozen_confirmed_possible=allocated, distinct_home_assignments_with_witness=len(home_assignments),
                minimum_confirmed=sum(min(x[1] for x in pairs) for pairs in groups.values()),
                maximum_possible=sum(max(x[2] for x in pairs) for pairs in groups.values()),
                mean_count_uniform_within_source_bounds=list(map(str, weights)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development_cards", type=Path)
    parser.add_argument("original_58_pair_coordinator_key", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.development_cards, args.original_58_pair_coordinator_key), indent=2))
