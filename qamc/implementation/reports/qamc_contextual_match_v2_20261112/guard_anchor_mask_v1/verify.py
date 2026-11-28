"""Check exact decision input differences and prior full-history grade lineage."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

EXP = run_path(str(Path(__file__).with_name("trial.py")))


def check():
    read, sha, original = (EXP[key] for key in ("read", "sha", "original"))
    cards, packets, jobs, pin = EXP["prepare"]()
    assert pin == read(EXP["PRIVATE"] / "FREEZE.json")
    _, full, prior_wires, _ = original["prepare"]()
    relative = {(uid, arm): drop for uid, arm, drop, _ in pin["requests"]}
    for key, packet in packets.items():
        uid, _ = key
        prior = full[uid]
        assert packet["task"] == prior["task"] and packet["draft"] == prior["draft"]
        assert packet["source_evidence"] == [
            item for item in prior["source_evidence"] if item["memory_id"] != relative[key]
        ]
        prior_wire = prior_wires[uid, "COMPILED"]
        wire = jobs[key]
        assert {k: v for k, v in prior_wire.items() if k != "messages"} == {
            k: v for k, v in wire.items() if k != "messages"
        }
        assert prior_wire["messages"][0] == wire["messages"][0]
    verified = set()
    modes = Counter()
    settled = read(EXP["PRIVATE"] / "SETTLED.json")
    rows = {(r["uid"], r["method"]): r for r in settled["rows"]}
    assert rows.keys() == jobs.keys()
    for path in (EXP["RUN"] / "MaskedActor/visible").glob("*/record.json"):
        receipt = read(path)
        unit = receipt["unit"]
        key = unit["root_id"], unit["method"]
        packet, row = packets[key], rows[key]
        expected = jobs[key]
        assert read(path.with_name("request.json")) == expected
        assert sha(expected) == receipt["request_sha256"]
        assert key not in verified
        verified.add(key)
        if receipt["status"] != "OK":
            assert row["answer"] is None
            continue
        raw = read(path.with_name("response.json"))["answer"]
        try:
            plan = EXP["old"]["parse_object"](raw)
            answer, mode = EXP["render"](plan, packet)
        except (ValueError, TypeError, KeyError):
            assert row["answer"] is None and row["disposition"] == "INVALID_COMMAND"
        else:
            assert answer == row["answer"] and mode == row["disposition"]
            modes[f"{key[1]}/{mode}"] += 1
    assert verified == jobs.keys()
    length_delta = {}
    for uid in cards:
        lengths = {item["memory_id"]: len(item["text"]) for item in full[uid]["source_evidence"]}
        short_uid = uid.split("/")[-1][:8]
        length_delta[short_uid] = lengths[relative[uid, "ANCHOR"]] - lengths[relative[uid, "PLACEBO"]]
    return {
        "reviewed_roots": len(cards),
        "verified_exact_single_source_masks": len(verified),
        "modes": dict(modes),
        "omitted_span_length_delta_anchor_minus_placebo": length_delta,
    }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
