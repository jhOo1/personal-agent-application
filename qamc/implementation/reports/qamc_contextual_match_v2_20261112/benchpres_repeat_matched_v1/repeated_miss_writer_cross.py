"""Locate archived same-evidence writing interventions on repeated development failures."""
from collections import Counter, defaultdict
import json

from repeated_attribute_overlap import assessed, inventory, run


def evaluate():
    rows, _ = inventory()
    index = {(r["uid"],r["draw"]): r for r in rows if r["method"] == run.GATE}
    targets = {}
    for uid in {uid for uid, _ in index}:
        a, b = (assessed(index[uid, d]) for d in (0, 1))
        repeated = [k for k in a.keys() & b.keys() if not a[k] and not b[k]]
        if repeated:
            key, = repeated
            targets[uid] = key
    assert len(targets) == 7
    folder = run.ROOT / "reports/qamc_contextual_match_v2_20261112/native_residual_v1"
    counts = defaultdict(Counter)
    overlap = Counter()
    seen = set()
    for panel in ("bench_realization_v1", "bench_realization_group_out_v1"):
        pairs = defaultdict(dict)
        for row in run.read(folder / panel / "RESULTS.json")["rows"]:
            pairs[row["uid"]][row["method"]] = row
        for uid, pair in pairs.items():
            assert uid not in seen
            seen.add(uid)
            stratum = "repeated" if uid in targets else "remaining"
            arms = {}
            for method in ("direct","content_first"):
                score = pair[method]["score"]
                labels = {(a["preference"], a["appropriate"]): a["label"] == "follow"
                          for a in score["decisions"]}
                assert len(labels) == len(score["decisions"]) and all(
                    a["label"] in {"follow","do_not_follow"} for a in score["decisions"])
                full = score["task_completeness"] == 5
                joint = full and all(value == k[1] for k, value in labels.items())
                arms[method] = joint
                tally = counts[stratum + "/" + method]
                tally.update(tasks=1, completeness_five=int(full), joint_pass=int(joint))
                if uid in targets:
                    tally["target_follow"] += labels[targets[uid]]
            overlap[f"{stratum}/direct={arms['direct']}/content={arms['content_first']}"] += 1
    return dict(assigned_repeated=7, matched_repeated=len(seen & targets.keys()),
                tasks=len(seen), arms=counts, paired_joint=overlap)


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2, sort_keys=True))
