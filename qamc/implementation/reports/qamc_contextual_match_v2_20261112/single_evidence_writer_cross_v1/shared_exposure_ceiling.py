"""Post-hoc ceiling for one exposure choice shared by both fixed writers."""
from collections import Counter
from pathlib import Path
import json

def analyze(families):
    result = {}
    for users in ("all", "A", "B", "C"):
        groups = [g for g in families if users == "all" or g[0]["role"] == users]
        answers = [row for g in groups for row in g]
        writers = ("native", "rp")
        modes = ("deployed_exposure", "full")
        def values(rows, mode):
            return [sum(r["match"][f"{w}_{mode}"] for r in rows) for w in writers]

        def ceiling(units):
            return sum(max(sum(values(rows, mode)) for mode in modes) for rows in units)

        joint = Counter()
        for r in answers:
            before, after = (values([r], mode) for mode in modes)
            joint[tuple(a-b for a,b in zip(after,before))] += 1
        result[users] = {
            "tasks": len(answers), "families": len(groups),
            "writer_outcomes": 2 * len(answers),
            "deployed": sum(values(answers, modes[0])), "full": sum(values(answers, modes[1])),
            "shared_choice_per_family": ceiling(groups),
            "shared_choice_per_task": ceiling([[r] for r in answers]),
            "separate_choice_per_writer_per_task": sum(
                max(r["match"][f"{w}_{m}"] for m in modes) for r in answers for w in writers),
            "native_rp_delta_counts": {str(k):v for k,v in sorted(joint.items())}}
    return result

if __name__ == "__main__":
    data = Path(__file__).with_name("ANONYMOUS_FAMILIES.json")
    print(json.dumps(analyze(json.loads(data.read_text())), indent=2))
