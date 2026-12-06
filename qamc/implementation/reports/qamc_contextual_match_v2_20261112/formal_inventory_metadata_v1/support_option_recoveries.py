"""Check the previous one-line interventions on all RP-only supporting-side action passes."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

from frozen_support_action import read, replay
from qamc.common import parse_object, sha


def reconstruct(root):
    votes = {}
    replay(root, votes)
    ids = sorted(u for u, pair in votes.items() if pair == ("fail","pass"))
    assert len(ids) == 4
    run = root / "optional_action_trial_v1"
    drafts = read(run / "private/drafts.json")
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    options = {}
    grades = {}
    for stage in ("Option", "DetailedJudge", "Figure14Judge"):
        for path in (run/stage/"visible").glob("*/record.json"):
            record = read(path)
            wire = read(path.with_name("request.json"))
            assert sha(wire) == record["request_sha256"] and record["status"] == "OK"
            reply = parse_object(read(path.with_name("response.json"))["answer"])
            if stage == "Option":
                payload = json.loads(wire["messages"][-1]["content"])
                options[json.dumps(payload,sort_keys=True)] = reply["option"].strip()
            else:
                unit = record["unit"]
                grades[unit["root_id"],unit["method"],stage] = (wire,reply)
    jobs = {}
    counts = Counter()
    for uid in ids:
        card = cards[uid]
        history = [s["text"] for s in card["sources"]]
        for arm in ("task","history"):
            payload = dict(task=card["task"],draft=drafts[uid],history=history if arm=="history" else [])
            addition = options[json.dumps(payload,sort_keys=True)]
            assert addition and addition not in drafts[uid] and len(addition)<=180
            answer = drafts[uid]+"\n\n"+addition
            jobs[uid,arm] = dict(task=card["task"],history=history,answer=answer)
            for track,field in (("DetailedJudge","match"),("Figure14Judge","MICRO")):
                wire,reply = grades[uid,arm,track]
                assert answer in wire["messages"][-1]["content"]
                m,n = map(int,re.fullmatch(r"(\d+)/(\d+)",reply[field]).groups())
                assert 0 <= m <= n == card["positions"]
                counts[arm+"/"+track] += m
        counts["positions"] += card["positions"]
    return counts,jobs


if __name__ == "__main__":
    data,_ = reconstruct(Path(sys.argv[1]))
    print(json.dumps(data,indent=2,sort_keys=True))
