"""Audit whether fixed-draft grading requests distinguish the two histories."""
from collections import Counter
import json
from pathlib import Path
import sys

TRACKS = ("DetailedJudge", "Figure14Judge")
MARK = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"
HERE = Path(__file__).resolve().parent


def summarize(pairs, identities):
    assert len(pairs) == len(identities)
    counts = {"same_both": Counter(), "changed_both": Counter(), "one_same": Counter()}
    for pair, same in zip(pairs, identities):
        shared = sum(all(d["scores"][t] == d["positions"] for t in TRACKS) for d in pair["directions"])
        assert len(same) == 2 and all(type(v) is bool for v in same)
        partition = "same_both" if all(same) else "one_same" if any(same) else "changed_both"
        counts[partition][str(shared)] += 1
    return {name: dict(histogram) for name, histogram in counts.items()}


def render(card, track, answer):
    frame = card["score_frames"][track]
    assert MARK not in answer
    assert sum(m["content"].count(MARK) for m in frame["messages"]) == 1
    messages = [dict(m, content=m["content"].replace(MARK, answer)) for m in frame["messages"]]
    return dict(frame, messages=messages, model="qwen3.8-flash")


def audit(research, pairs):
    archive = research / "runs" / HERE.parent.name
    frozen = json.loads((archive / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())
    cards = frozen["cards"]
    answers = {}
    for path in archive.glob("qamc_p_fixed_writer_history_v1*/Writer*/visible/*/record.json"):
        receipt = json.loads(path.read_bytes())
        if receipt["status"] != "OK" or receipt["unit"]["method"] != "KEEP":
            continue
        uid = receipt["unit"]["root_id"]
        assert uid not in answers and receipt["reference_config_sha256"] == frozen["service"]
        answers[uid] = json.loads(path.with_name("response.json").read_bytes())["answer"]
    identities = []
    for pair in pairs:
        left, right = (
            next(uid for uid in answers if uid.endswith("/" + "/".join(side)))
            for side in pair["histories"]
        )
        a, b = cards[left], cards[right]
        assert a["task"] == b["task"] and a["sources"] != b["sources"] and answers[left] != answers[right]
        same = []
        for track in TRACKS:
            identity = [render(a, track, answers[uid]) == render(b, track, answers[uid]) for uid in (left, right)]
            assert identity[0] == identity[1]
            same.append(identity[0])
        identities.append(same)
    return {"identical_grade_requests": identities, "shared_draft_counts": summarize(pairs, identities)}


if __name__ == "__main__":
    pairs = json.loads((HERE / "RESULTS.json").read_bytes())["pairs"]
    if len(sys.argv) == 2:
        print(json.dumps(audit(Path(sys.argv[1]).resolve(), pairs), indent=2, sort_keys=True))
    else:
        report = json.loads((HERE / "FRAME_IDENTITY.json").read_bytes())
        assert report["shared_draft_counts"] == summarize(pairs, report["identical_grade_requests"])
        print(json.dumps(report["shared_draft_counts"], sort_keys=True))
