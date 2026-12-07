"""Compare original third-wave model receipts; emit only grouped counts and two case sizes."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def summarize(archive):
    def rows(path):
        return json.loads((archive / path).read_bytes())["rows"]

    memgate = rows("persist_memgate_third_wave_v1/RESULTS.json")
    earlier = rows("persist_memgate_matched_actor_v1/RESULTS.json")
    selected = rows("persist_exposure_fr3_v1/Matched3_SETTLED.json")
    evidence = {r["uid"]: r["selected"] for r in earlier if r["wave"] == 1}
    assert set(memgate) == set(evidence) == {r["uid"] for r in selected} and len(memgate) == 19
    counts = defaultdict(Counter)
    examples = {}
    for row in selected:
        uid = row["uid"]
        assert row["repeat"] == 3
        left, right = row["methods"]["SELECTED"], memgate[uid]
        a, b = left["actor"], right["actor"]
        shared = a["request_sha256"] == b["request_sha256"]
        if shared:
            assert (a.get("answer"), a["status"]) == (b.get("answer"), b["status"])
        scores = [cell["score"]["rating"] if cell["score"] else None for cell in (left, right)]
        if None in scores:
            verdict = "unknown"
        elif (scores[0] < 3) == (scores[1] < 3):
            verdict = "both_pass" if scores[0] < 3 else "both_fail"
        else:
            verdict = "selected_only" if scores[0] < 3 else "memgate_only"
        counts[row["track"]]["/".join(("shared" if shared else "different", verdict))] += 1
        if uid.split("/")[-1] in {"0029f0207bca5c333cdc", "a47fceb8a723eb6ffbe7"}:
            name = "museum" if uid.endswith("0029f0207bca5c333cdc") else "welcome"
            examples[name] = dict(available=evidence[uid]["available"], selected=row["exposure"]["count"],
                                  memgate=len(evidence[uid]["kept"]), same_request=shared, ratings=scores)
    assert len(examples) == 2
    return dict(by_track=counts, examples=examples)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
