"""Join two previously scored development archives on the masked roster's original task."""
import argparse
from collections import Counter
import json
from pathlib import Path

from all_pair_transfer import verdict


def strict(scores, positions):
    matched = []
    for track in ("DetailedJudge", "Figure14Judge"):
        grade = scores.get(track) or {}
        value = grade.get("match") if track == "DetailedJudge" else grade
        if grade.get("status") == "OK" and value and value.get("matched") is not None:
            assert value["positions"] == positions
            matched.append(value["matched"])
        else:
            matched.append(None)
    return verdict(matched, positions)


def summarize(root, key):
    def load(relative):
        return json.loads((root / relative).read_bytes())
    cards = load("figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    arms = load("qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
    rows = load("qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]
    wide = {row["uid"]: row for row in rows}
    assert len(wide) == len(rows)
    alternate_rows = load("figure17_memgate_wide_v1/private/SETTLED.json")["rows"]
    alternate = {row["uid"]: row for row in alternate_rows}
    answers = {(uid, arm): body for uid, arm, body in
               load("figure17_memgate_wide_v1/private/ANSWERS.json")}
    assert len(alternate) == len(alternate_rows) and alternate.keys() == wide.keys()
    cross = Counter()
    duplicates = Counter()
    homes = {cell["original_uid"] for cell in json.loads(key.read_bytes())}
    assert len(homes) == len({cards[u]["group"] for u in homes}) == 24
    outcomes = Counter()
    for uid in homes:
        n = cards[uid]["positions"]
        if any(strict({t: results.get(uid, {}).get(a) for t, results in arms.items()}, n)
               != "fail" for a in ("KEEP", "EMPTY")):
            continue
        row = wide[uid]
        assert row["group"] == cards[uid]["group"] and row["positions"] == n
        names = ("NATIVE", "MEMGATE", "FULL")
        states = tuple(strict(row["arms"][a]["scores"], n) for a in names)
        outcomes[states] += 1
        other = alternate[uid]
        assert (other["positions"], other["group"]) == (n, row["group"])
        other_states = tuple(strict(other["arms"][a]["scores"], n) for a in names)
        def pool_status(values):
            return "pass" if "pass" in values else "unknown" if "unknown" in values else "fail"
        cross[pool_status(states), pool_status(other_states)] += 1
        if "pass" in states:
            texts = {answers[uid, a] for a, state in zip(names, states) if state == "pass"}
            duplicates[len(texts)] += 1
    assert sum(outcomes.values()) == 17
    return {"order": ["IPE-C/Figure17", "MemGate/Figure17", "FULL/Figure17"],
            "Qwen_then_GPT41_pool": {"/".join(k): v for k, v in sorted(cross.items())},
            "distinct_Qwen_passing_texts_per_recovered_family": dict(duplicates),
            "patterns": {"/".join(k): v for k, v in sorted(outcomes.items())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("key", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.root, args.key), indent=2))
