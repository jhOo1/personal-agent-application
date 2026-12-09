"""Audit whether fixed-draft grading requests distinguish the two histories."""
from collections import Counter, defaultdict
from hashlib import sha256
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


def archived_inputs(research):
    archive = research / "runs" / HERE.parent.name
    frozen = json.loads((archive / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())
    answers = {}
    for path in archive.glob("qamc_p_fixed_writer_history_v1*/Writer*/visible/*/record.json"):
        receipt = json.loads(path.read_bytes())
        if receipt["status"] != "OK" or receipt["unit"]["method"] != "KEEP":
            continue
        uid = receipt["unit"]["root_id"]
        assert uid not in answers and receipt["reference_config_sha256"] == frozen["service"]
        answers[uid] = json.loads(path.with_name("response.json").read_bytes())["answer"]
    return archive, frozen, answers


def endpoints(pair, answers):
    return tuple(next(uid for uid in answers if uid.endswith("/" + "/".join(side)))
                 for side in pair["histories"])


def audit(research, pairs):
    _, frozen, answers = archived_inputs(research)
    cards = frozen["cards"]
    identities = []
    for pair in pairs:
        left, right = endpoints(pair, answers)
        a, b = cards[left], cards[right]
        assert a["task"] == b["task"] and a["sources"] != b["sources"] and answers[left] != answers[right]
        same = []
        for track in TRACKS:
            identity = [render(a, track, answers[uid]) == render(b, track, answers[uid]) for uid in (left, right)]
            assert identity[0] == identity[1]
            same.append(identity[0])
        identities.append(same)
    return {"identical_grade_requests": identities, "shared_draft_counts": summarize(pairs, identities)}


def score_cache(research, pairs):
    archive, frozen, answers = archived_inputs(research)
    cards = frozen["cards"]
    directories = (
        "qamc_p_fixed_writer_history_v1_independent",
        "qamc_p_fixed_writer_history_v1",
        "sleep_history_crossover_v1",
        "applicable_pair_crossover_v1",
        "applicable_failure_transfer_v1",
        "rpeval_generative_quality_regrade_v1",
        "rpeval_released_judge_bridge_v1",
    )

    def canonical(wire):
        return json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

    cached = defaultdict(list)
    receipt_counts = {}
    for name in directories:
        receipts = 0
        for path in (archive / name).rglob("record.json"):
            req = path.with_name("request.json")
            if not req.is_file():
                continue
            result = json.loads(path.read_bytes())
            if (result["status"] != "OK"
                    or result.get("reference_config_sha256") != frozen["service"]
                    or result.get("returned_models") != ["gpt-4.1"]):
                continue
            wire = json.loads(req.read_bytes())
            if wire.get("model") == "gpt-4.1":
                request = canonical(wire)
                assert result["request_sha256"] == sha256(request.encode()).hexdigest()
                cached[request].append(path.with_name('response.json'))
                receipts += 1
        receipt_counts[name] = receipts

    counts = {}
    own_pass = {}
    for track in TRACKS:
        cells = {"own": [], "cross": [], "cross_changed": []}
        denominators = {}
        for pair in pairs:
            left, right = endpoints(pair, answers)
            for target, donor in ((left, right), (right, left)):
                own = canonical(dict(render(cards[donor], track, answers[donor]), model="gpt-4.1"))
                cross = canonical(dict(render(cards[target], track, answers[donor]), model="gpt-4.1"))
                assert denominators.setdefault(own, cards[donor]["positions"]) == cards[donor]["positions"]
                cells["own"].append(own)
                cells["cross"].append(cross)
                if own != cross:
                    cells["cross_changed"].append(cross)
        counts[track] = {
            label: dict(logical=len(arms), distinct=len(set(arms)), exact_receipt_hits=len(set(arms) & cached.keys()))
            for label, arms in cells.items()
        }
        field = {"DetailedJudge": "match", "Figure14Judge": "MICRO"}[track]
        scored = []
        for request, positions in denominators.items():
            reads = set()
            for response in cached.get(request, ()):
                reply = json.loads(response.read_bytes())
                assert reply["model"] == "gpt-4.1"
                answer = reply["answer"].strip()
                if answer.startswith("```"):
                    answer = answer.split("\\n", 1)[1].rsplit("```", 1)[0]
                try:
                    matched, total = map(int, json.loads(answer)[field].split("/"))
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                assert 0 <= matched <= total == positions
                reads.add(matched)
            assert len(reads) <= 1
            if reads:
                scored.append(reads.pop() == positions)
        own_pass[track] = dict(assigned=len(denominators), graded=len(scored), full_passes=sum(scored))
    return {"checked_development_archives": receipt_counts, "comparisons": counts,
            "own_history_gpt41": own_pass, "new_model_requests": 0}


if __name__ == "__main__":
    pairs = json.loads((HERE / "RESULTS.json").read_bytes())["pairs"]
    if len(sys.argv) == 3 and sys.argv[2] == "--score-cache":
        print(json.dumps(score_cache(Path(sys.argv[1]).resolve(), pairs), indent=2, sort_keys=True))
    elif len(sys.argv) == 2:
        print(json.dumps(audit(Path(sys.argv[1]).resolve(), pairs), indent=2, sort_keys=True))
    else:
        report = json.loads((HERE / "FRAME_IDENTITY.json").read_bytes())
        assert report["shared_draft_counts"] == summarize(pairs, report["identical_grade_requests"])
        print(json.dumps(report["shared_draft_counts"], sort_keys=True))
