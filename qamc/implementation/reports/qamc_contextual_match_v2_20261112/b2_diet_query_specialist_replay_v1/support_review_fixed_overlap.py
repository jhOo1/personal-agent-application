"""Quantify overlap of frozen Support review forms with the 58-task writer intervention."""
import json
from collections import Counter
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_bytes())


def audit(runs):
    forms = runs / "support_cross_history_review_v1/original"
    cards = load(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    key = load(forms / "coordinator_only.json")
    primary = {}
    for i in range(1, 5):
        rows = [json.loads(line) for line in (forms / f"reviewer_{i}.jsonl").read_text().splitlines()]
        primary.update({r["item"]: r for r in rows})
    review = {(e["original_uid"], e["arm"]): primary[e["item"]]["answer"] for e in key
              if e["original_uid"] == e["history_uid"]}
    home = {u for u, _ in review}
    assert len(home) == 14 and len(review) == 28
    first = runs / "qamc_p_fixed_writer_history_v1"
    independent = runs / "qamc_p_fixed_writer_history_v1_independent"
    writer = load(independent / "private/SETTLED.json")["writers"]
    assert len(writer) == 58
    shared = home.intersection(writer)
    receipts = {}
    for run in (first, independent):
        for path in run.glob("Writer*/visible/*/record.json"):
            r = load(path)
            uid, arm = r["unit"]["root_id"], r["unit"]["method"]
            if uid in shared and r["status"] == "OK":
                answer = load(path.with_name("response.json"))["answer"]
                assert receipts.setdefault((uid, arm), answer) == answer
    same = Counter()
    for uid in shared:
        for review_arm, fixed_arm in (("RP","KEEP"), ("EMPTY","EMPTY")):
            assert writer[uid][fixed_arm] == "OK" and (uid, fixed_arm) in receipts
            same[review_arm] += review[uid, review_arm] == receipts[uid, fixed_arm]
    return dict(review_families=len(home), fixed_writer_tasks=len(writer),
                matching_source_groups=len({cards[u]["group"] for u in home} &
                                           {cards[u]["group"] for u in writer}),
                exact_support_assignments=len(shared), identical_answers=dict(same))


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
