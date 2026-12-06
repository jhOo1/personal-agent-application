"""Check archived action verdict coverage for frozen supporting-side QAMC deliveries."""
import json
from collections import Counter
from pathlib import Path
import sys

from astra_crossed_support import cells, MODEL, PROMPT, valid


def read(path):
    return json.loads(path.read_bytes())


def replay(root, support_votes=None, uncovered=None):
    forms = root / "support_cross_history_review_v1"
    base = dict(cells(forms))
    drafts = read(root / "optional_action_trial_v1/private/drafts.json")
    roster = read(forms / "original/coordinator_only.json")
    cells_by_family = {}
    for row in roster:
        if row["arm"] != "RP":
            continue
        uid = row["original_uid"]
        side = "support" if uid == row["history_uid"] else "ignore"
        payload = dict(base[row["item"]], answer=drafts[uid])
        cells_by_family.setdefault(row["family"], {})[side] = payload
    assert len(cells_by_family) == 14
    def key(payload):
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)
    # Use the first presentation of each reference, never choose by verdict.
    primary = [root / "astra_crossed_support_v1" / row["item"] for row in roster]
    for folder in ("astra_crossed_drive_v1", "astra_paired_deployments_v1", "astra_rp_driving_v1"):
        primary.extend(sorted(p.parent for p in (root / folder).glob("*/request.json")))
    archive = {}
    for path in primary:
        req = read(path / "request.json")
        if req["model"] != MODEL or req["messages"][0]["content"] != PROMPT:
            continue
        payload = json.loads(req["messages"][1]["content"])
        value = key(payload)
        if value in archive:
            continue
        rec = read(path / "receipt.json")
        vote = "missing"
        if rec["status"] == "valid":
            rating = read(path / "rating.json")
            assert rec["returned_model"] == MODEL and valid(rating, payload)
            vote = rating["verdict"]
        archive[value] = vote
    outcomes = Counter()
    support_rows = {row["family"]: row for row in roster if row["arm"] == "RP"
                    and row["original_uid"] == row["history_uid"]}
    for family, pair in cells_by_family.items():
        a,b = (pair[s] for s in ("support","ignore"))
        assert a["answer"] == b["answer"] and a["task"] == b["task"] and a["history"] != b["history"]
        if support_votes is not None:
            row = support_rows[family]
            support_votes[row["original_uid"]] = (archive.get(key(a), "uncovered"),
                                                  archive[key(base[row["item"]])])
        if uncovered is not None:
            for side, payload in pair.items():
                if key(payload) not in archive:
                    uncovered[family, side] = payload
        outcomes["/".join(archive.get(key(p), "uncovered") for p in (a,b))] += 1
    return dict(families=len(cells_by_family), support_then_ignore=outcomes)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
