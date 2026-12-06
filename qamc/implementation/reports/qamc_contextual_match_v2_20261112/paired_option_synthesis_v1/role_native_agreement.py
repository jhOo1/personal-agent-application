"""Pair role-level preferences with native scores for the exact same final texts."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "self_contained_option_writer_v1"))
from support_review import MODEL, PROMPT, SYNTHESIS, prepare, read, valid


def replay(root):
    study = root / "paired_option_synthesis_v1"
    frozen = read(study / "private/SETTLED.json")
    uids = sorted(frozen["writers"], key=lambda uid: hashlib.sha256(uid.encode()).digest())
    jobs = prepare(root, SYNTHESIS)
    assert len(jobs) == len(uids)
    groups = defaultdict(Counter)
    for n, pair, arms in jobs:
        uid = uids[n]
        out = root / "synthesis_role_review_v1" / str(n)
        receipt = read(out / "receipt.json")
        request = read(out / "request.json")
        assert request["model"] == MODEL and request["messages"][0]["content"] == PROMPT
        assert json.loads(request["messages"][1]["content"]) == json.loads(json.dumps(pair))
        group = "unresolved"
        if receipt["status"] == "valid":
            rating = read(out / "rating.json")
            assert valid(rating, pair) and receipt["returned_model"] == MODEL
            chosen = {dict(zip(("X", "Y"), arms))[item["winner"]] for item in rating["items"]
                      if item["winner"] in ("X", "Y")}
            group = "+".join(sorted(chosen)) or "no_preference"
        counts = groups[group]
        counts["tasks"] += 1
        for track in ("DetailedJudge", "Figure14Judge"):
            row = frozen["grades"][track][uid]
            assert all(row[arm]["status"] == "OK" for arm in arms)
            scores = {arm: row[arm].get("match", row[arm])["matched"] for arm in arms}
            delta = scores["OPTION"] - scores["FREE"]
            counts[track + "_net"] += delta
            counts[track + ("_OPTION" if delta > 0 else "_FREE" if delta < 0 else "_tie")] += 1
    return groups


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
