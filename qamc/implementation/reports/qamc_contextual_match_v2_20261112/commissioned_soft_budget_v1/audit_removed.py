"""Audit author's legitimate records physically removed by RANKED. Offline only."""
import hashlib
import json
import re
import sys
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def audit(root):
    folder = root / "commissioned_soft_budget_v1"
    spec = read(folder / "private/FROZEN.json")
    settled = read(folder / "private/SETTLED.json")
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    requests = {(u, a): h for u, a, h in spec["requests"]}
    paths = {}
    for path in folder.glob("Writer/visible/*/record.json"):
        rec = read(path)
        paths[rec["request_sha256"]] = path.parent
    rows = []
    for uid in settled["rows"]:
        card = cards[uid]
        prompt = card["score_frames"]["DetailedJudge"]["messages"][-1]["content"]
        roles = re.search(r"【intent】[：:]\s*([ABC]+)", prompt)[1]
        assert len(card["sources"]) == len(roles)
        author = {s["memory_id"]: role for s, role in zip(card["sources"], roles)}
        seen = {}
        scores = {}
        receipts = {}
        for arm in ("FULL", "RANKED"):
            directory = paths[requests[uid, arm]]
            wire = read(directory / "request.json")
            packet = json.loads(wire["messages"][1]["content"])
            seen[arm] = {r["memory_id"] for r in packet["history"]}
            receipts[arm] = hashlib.sha256(read(directory / "response.json")["answer"].encode()).hexdigest()
            scores[arm] = [settled["grades"][t][uid][arm] for t in ("DetailedJudge", "Figure14Judge")]
            scores[arm] = [scores[arm][0]["match"]["matched"], scores[arm][1]["matched"]]
        for mid in sorted(seen["FULL"] - seen["RANKED"]):
            if author[mid] in ("B", "C"):
                rows.append(dict(case=uid.split("/")[-2:], role=author[mid], source=mid,
                                 positions=len(roles), match=scores, answer_sha256=receipts))
    return rows


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
