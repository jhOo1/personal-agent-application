"""Calculate aggregate automatic references on the already masked human-review roster."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from all_pair_transfer import HERE, analyze, rows, verdict


def summarize(cards_file, key_file, *, event_by_family=None):
    cards = json.loads(cards_file.read_bytes())["cards"]
    original = sorted(uid for uid, c in cards.items() if c["domain"] == "RPEval")
    paired = json.loads((HERE.parent / "b2_same_task_delivery_v1/PAIRED_ROWS.json").read_bytes())
    assert len(original) == len(paired) == 151
    mapping = {u:(r["family"], r["input_group"]) for u,r in zip(original, paired)}
    multiplicity = Counter(mapping.values())
    grades = {(r["task"], r["task_history"]):r for r in rows("QWEN_WRITER_CORRECTION.json")["rows"]}
    for uid, pair in mapping.items():
        assert cards[uid]["stratum"] == grades[pair]["stratum"]
    assignments = defaultdict(list)
    for row in json.loads(key_file.read_bytes()):
        assignments[row["family"]].append(row)
    keep_shared = {}
    analyze(keep_shared)
    counts = Counter()
    groups = set()
    for cells in assignments.values():
        home, = {r["original_uid"] for r in cells}
        away, = {r["history_uid"] for r in cells if r["history_uid"] != home}
        assert len(cells) == len({(r["arm"],r["history_uid"]) for r in cells}) == 4
        assert cards[home]["task"] == cards[away]["task"]
        groups.add(cards[home]["group"])
        family, h = mapping[home]
        assert multiplicity[mapping[home]] == multiplicity[mapping[away]] == 1
        other_family, a = mapping[away]
        assert family == other_family and cards[away]["stratum"] == "all_A"
        record = grades[family,h]
        assert record["stratum"] == "contains_C" and record["intervened"]
        k,e = (verdict(record["scores"][arm], record["positions"]) for arm in ("KEEP","EMPTY"))
        shared = keep_shared[family,a,h]
        assert shared != "pass" or k == "pass"
        if event_by_family is not None:
            event_by_family[cells[0]["family"]] = (e == "fail" and shared == "pass")
        counts[k,e,shared] += 1
    assert len(groups) == len(assignments) == sum(counts.values()) == 24
    return {"families": len(groups), "own_KEEP__own_EMPTY__KEEP_shared": {
            "/".join(c): n for c,n in sorted(counts.items())}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_development_cards", type=Path)
    p.add_argument("private_coordinator_key", type=Path)
    a = p.parse_args()
    print(json.dumps(summarize(a.private_development_cards, a.private_coordinator_key), indent=2))
