"""Count naturally occurring single-record changes within the exposed 300-task roster."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import json
import sys

from replay import collect, FULL, EMPTY, value


def read(path):
    return json.loads(path.read_bytes())


def analyze(research):
    src = research / "reports/qamc_contextual_match_v2_20261112/rpeval_formal_multi_coverage_v1"
    roster = read(src / "PLAN.json")["cases"]
    tasks = read(src / "PUBLIC_TASKS.json")
    assert len(roster) == len(tasks) == 300 and {r["uid"] for r in roster} == tasks.keys()
    endpoints = {r["uid"]: r for r in collect(src.parent)}
    estimates = {r["uid"]: r["policies"]["IPE_ONLY"]["policy"] for r in read(src / "RPR_RANK_FUSION_AUDIT_300.json")["rows"]}
    contrasts = []
    groups = defaultdict(list)
    for r in roster:
        assert r["independent_confirmation"] is False
        t = tasks[r["uid"]]
        path = research / r["evaluation_path"]
        assert path.resolve().parent == (src / "evaluation_only").resolve()
        ref = read(path)
        texts = [m["text"] for m in t["memories"]]
        roles = ref["intent_type"]
        assert ref["question"] == t["query"] and len(texts) == len(roles) == len(ref["persona"])
        assert [m["memory_id"] for m in t["memories"]] == [f"M{i}" for i in range(len(texts))]
        if r["track"] == "explicit":
            assert texts == ref["persona"]
        key = json.dumps([t[k] for k in ("query", "current_context", "fixed_facts")], sort_keys=True)
        groups[key].append((texts, list(roles), r["uid"]))
    counts, coverage = Counter(), defaultdict(set)

    def record(name, group):
        counts[name] += 1
        coverage[name].add(group)

    for group, histories in groups.items():
        for left, right in combinations(histories, 2):
            (x, rx, before), (y, ry, after) = sorted((left, right), key=lambda v: len(v[0]))
            record("all pairs", group)
            if len(x) == len(y):
                record("same size", group)
                if sum((Counter(x) - Counter(y)).values()) == 1:
                    record("one replacement ignoring order", group)
                    if sum(a != b for a, b in zip(x, y)) == 1:
                        record("one replacement preserving order", group)
            elif len(y) == len(x) + 1 and not (Counter(x) - Counter(y)):
                record("one insertion ignoring order", group)
                indices = [i for i in range(len(y)) if y[:i] + y[i+1:] == x]
                if indices:
                    record("one insertion preserving order", group)
                    labels = {ry[i] for i in indices if ry[:i] + ry[i+1:] == rx}
                    if len(labels) == 1:
                        label = next(iter(labels))
                        record("insertion unchanged roles " + label, group)
                        if set(rx) == {"A"}:
                            record("all ignore plus " + label, group)
                            pair = {"added_role": label}
                            for side, uid in (("before", before), ("after", after)):
                                row = endpoints.get(uid)
                                pair[side] = None if row is None else {
                                    "positions": row["size"], "chosen": row["chosen"],
                                    "full_match_positions": value(row, FULL, "match"),
                                    "empty_match_positions": value(row, EMPTY, "match"),
                                    "no_grade_flags": row["clean"]}
                            if len(indices) == 1:
                                i = indices[0]
                                prediction = estimates[after]
                                pair["added_prediction"] = prediction[i]
                                pair["retained_predictions_unchanged"] = prediction[:i] + prediction[i+1:] == estimates[before]
                            if before in endpoints and after in endpoints:
                                pair["identical_task_only_answer"] = endpoints[before]["text"] == endpoints[after]["text"]
                            contrasts.append(pair)
    metrics = ["all pairs", "same size", "one replacement ignoring order", "one replacement preserving order",
               "one insertion ignoring order", "one insertion preserving order"]
    metrics.extend(prefix + label for prefix in ("insertion unchanged roles ", "all ignore plus ") for label in "ABC")
    return {"assignments": len(tasks), "task_groups": len(groups), "endpoint_pairs": contrasts,
            "comparisons": {k: {"pairs": counts[k], "task_groups": len(coverage[k])} for k in metrics}}


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2))
