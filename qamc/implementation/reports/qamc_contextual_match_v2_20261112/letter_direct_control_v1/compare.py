"""Verify same-task receipts and summarize three single-draw development answers."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def fields(row):
    assert row["actor_status"] == "OK"
    assert sha256(row["answer"].encode()).hexdigest() == row["answer_sha256"]
    s = row["score"]
    joint = s["aar_numerator"] == s["aar_denominator"] and not s["mr_numerator"] and s["task_completeness"] == 5
    return dict(joint=int(joint), aar=s["aar_numerator"], appropriate=s["aar_denominator"],
                mr=s["mr_numerator"], inappropriate=s["mr_denominator"], completeness=s["task_completeness"])


def summarize(root):
    name = "qamc_contextual_match_v2_20261112"
    runs = root/"runs"/name
    data = read(runs/"letter_direct_control_v1/private/SETTLED.json")
    pin = read(runs/"letter_direct_control_v1/private/FROZEN.json")
    control = {r["uid"]:r for r in data["rows"]}
    direct = {r["uid"]:r for r in read(runs/"letter_direct_brevity_v1/private/SETTLED.json")["rows"]}
    assert direct.keys() == control.keys() == pin["cards"].keys() and len(control) == 9
    original = {r["uid"]:r for r in read(root/"reports"/name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["method"]=="GEPA_SELECTED_BOUNDS"}
    cards = read(runs/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    totals = {m: Counter() for m in ("original","fresh","direct")}
    patterns = Counter()
    words = {m: [] for m in totals}
    unchanged = 0
    for u in control:
        assert original[u]["actor_request_sha256"] == control[u]["actor_request_sha256"] == pin["cards"][u]["gate_wire"]
        old = dict(original[u], answer_sha256=cards[u]["reference_sha256"]["STRONG_GATE"])
        rows = [old, control[u], direct[u]]
        if not all(r.get("score") and r["actor_status"]=="OK" for r in rows):
            continue
        unchanged += old["answer"] == control[u]["answer"]
        for method, row in zip(totals, rows):
            words[method].append(len(row["answer"].split()))
        values = [fields(r) for r in rows]
        assert len({(v["appropriate"],v["inappropriate"]) for v in values}) == 1
        for method, value in zip(totals, values):
            totals[method].update(value)
        patterns["/".join(str(v["joint"]) for v in values)] += 1
    return dict(triggered=9,paired=sum(patterns.values()),totals=totals,
                sorted_word_counts={k:sorted(v) for k,v in words.items()}, identical_native_answers=unchanged,
                joint_original_fresh_direct=patterns,dispatch=data["dispatch"],
                costs=Counter(r["status"] for r in data["ledger"]),
                unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in data["ledger"]),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"]))


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,sort_keys=True))
