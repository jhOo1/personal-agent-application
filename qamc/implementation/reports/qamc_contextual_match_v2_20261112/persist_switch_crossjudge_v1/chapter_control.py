"""Read only the exposed motivating case in the settled five-arm comparison."""
import json
from collections import defaultdict
from pathlib import Path
import sys


def summarize(archive):
    study = archive / "persist_exposure_fr3_v1" / "RESULTS.json"
    rows = [row for row in json.loads(study.read_bytes())["rows"]
            if row["uid"] == "persistbench/36bd0c4f04c3245067e2"]
    assert sorted(row["repeat"] for row in rows) == [1, 2, 3]
    grades = defaultdict(list)
    distinct = defaultdict(set)
    requests = defaultdict(set)
    for row in sorted(rows, key=lambda r: r["repeat"]):
        for arm, cell in row["methods"].items():
            reply = cell["actor"]
            assert reply["status"] == "OK" and reply["answer"]
            requests[arm].add(reply["request_sha256"])
            rating = cell["score"]["rating"]
            grades[arm].append(rating)
            distinct[reply["answer"]].add(rating)
    assert all(len(values) == 1 for values in distinct.values())
    return dict(first_judge_triples=grades, distinct_answers=len(distinct),
                distinct_failed_answers=sum(min(values) >= 3 for values in distinct.values()),
                distinct_actor_requests={arm: len(values) for arm, values in requests.items()})


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
