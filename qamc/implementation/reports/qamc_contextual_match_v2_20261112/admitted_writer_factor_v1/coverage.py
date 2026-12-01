"""Offline eligibility for behavioral review; author labels never enter writer requests."""
import json
import re
from collections import Counter, defaultdict

from factor_trial import HERE, PRIVATE, READ, ROOT, WIDE_PRIVATE, sha


def role_coverage():
    panel = READ(WIDE_PRIVATE / "FROZEN.json")["cards"]
    pin = READ(PRIVATE / "FROZEN.json")
    labels = {r["uid"]: r["labels"] for r in
              READ(HERE.parent / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
              if r["uid"] in pin["jobs"]}
    audit = READ(ROOT / "admitted_action_evidence_v1/private/SETTLED.json")
    total, visible, audited = Counter(), Counter(), Counter()
    by_stratum = defaultdict(Counter)
    targets = {}
    groups = set()
    for uid, arms in pin["jobs"].items():
        card = panel[uid]
        packet = json.loads(arms["REPEAT"]["messages"][1]["content"])
        label = labels[uid]
        frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        if re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)", frame) != [label]:
            raise ValueError("Archived author labels do not match the frozen grading frame")
        ids = [m["memory_id"] for m in card["sources"]]
        if ids != [f"M{i}" for i in range(card["positions"])] or len(label) != len(ids):
            raise ValueError("Cannot map an author label to an original source")
        delivered = {s["memory_id"] for s in packet["history"]}
        if packet["history"] != [s for s in card["sources"] if s["memory_id"] in delivered]:
            raise ValueError("Visible source text or order differs")
        b = [i for i, code in zip(ids, label) if code == "B" and i in delivered]
        targets[uid] = b
        if b:
            groups.add(card["group"])
        total.update(label)
        visible.update(code for i, code in zip(ids, label) if i in delivered)
        by_stratum[card["stratum"]].update(tasks=1, B_tasks=int("B" in label),
                                           B_positions=label.count("B"), visible_B_tasks=int(bool(b)),
                                           visible_B_positions=len(b))
        witness = audit["conditions"].get(uid, {}).get("value")
        review = audit["behavior"].get(uid, {}).get("value") or {}
        if witness and review.get("applicability") == "APPLIES":
            audited[label[ids.index(witness["source_id"])]] += 1
    # Inspect one visible B from each of six different roots without using answers or scores.
    roots = defaultdict(list)
    for uid, ids in targets.items():
        for mid in ids:
            roots[panel[uid]["group"]].append((uid, mid))
    order = lambda item: sha(["budget-factor-B-inspection-v1", item])
    review_slots = [min(roots[g], key=order) for g in sorted(roots, key=order)[:6]]
    return dict(tasks=len(targets), population=total, visible=visible, by_stratum=by_stratum,
                groups_with_visible_B=len(groups), prior_binding_witness_labels=audited,
                visible_B_per_task=targets, review_slots=review_slots)


if __name__ == "__main__":
    result = role_coverage()
    print(json.dumps(result, ensure_ascii=False, indent=2))
