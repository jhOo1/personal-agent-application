"""Retrospective strict letter-level success using frozen project scores only."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"
ALIASES = {"GEPA_SELECTED_BOUNDS": "STRONG_GATE", **{a: a for a in (
    "DES2GEN_FULL", "PAPER_SELECTIVITY", "MEMADAPTER_FULL", "RPR_PAPER_FULL")}}


def read(path):
    return json.loads(path.read_text())


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def measures(score):
    return tuple(score[key] for key in ("aar_numerator", "aar_denominator", "mr_numerator",
                                        "mr_denominator", "task_completeness"))


def totals(rows):
    a, n, m, k, c = map(sum, zip(*rows))
    return {"AAR": [a, n], "MR": [m, k], "completeness_points": [c, 5 * len(rows)]}


def passed(row):
    a, n, m, _, c = row
    return a == n and m == 0 and c == 5


def compare(ids, panel, ref, cards):
    counts = Counter()
    by_profile = Counter()
    for uid in ids:
        a, b = panel[uid, CANDIDATE], panel[uid, ref]
        left, right = passed(a), passed(b)
        counts["both" if left and right else "candidate_only" if left else "reference_only" if right else "neither"] += 1
        by_profile[cards[uid]["group"]] += int(left) - int(right)
    return {"pairs": len(ids), "paired_outcomes": dict(counts),
            "profiles": dict(Counter("gain" if d > 0 else "loss" if d < 0 else "tie" for d in by_profile.values()))}


def main():
    cards = read(ROOT / "b2_letter_reverse_transfer_v1/private/FROZEN.json")["cards"]
    assert len(cards) == read(HERE / "BRANCH_EVIDENCE.json")["BenchPreS"]["KEEP"]["assigned"] == 31
    panel = {}
    for row in read(ROOT / "b2_direct_packet_v1/private/SETTLED.json")["rows"]:
        uid = row["uid"]
        if uid in cards and row["method"] == "GENERAL_ONE":
            assert sha256(row["answer"].encode()).hexdigest() == cards[uid]["base_answer"]
            assert digest(row["score"]) == cards[uid]["base_score"]
            panel[uid, CANDIDATE] = measures(row["score"])
    for archive in ("paper_baseline_validation_156_v1", "benchpres_matched_paper_v1"):
        for row in read(HERE.parent / archive / "RESULT_ROWS.json"):
            uid, arm = row["uid"], ALIASES.get(row["method"])
            if uid in cards and arm and row.get("score") and row.get("actor_status") == "OK":
                value = measures(row["score"])
                assert panel.setdefault((uid, arm), value) == value
    archive = read(HERE / "EXTERNAL.json")["BenchPreS"]
    common = sorted(u for u in cards if all((u, a) in panel for a in [CANDIDATE, *ALIASES.values()]))
    assert len(common) == archive["common_across_tracks"]["tasks"] == 27
    result = {}
    for arm in ALIASES.values():
        pair = sorted(u for u in cards if (u, arm) in panel)
        for ids, old in ((common, archive), (pair, archive["candidate_opponent_pairs"][arm])):
            for a in [CANDIDATE, arm]:
                assert totals([panel[u, a] for u in ids]) == old["common_across_tracks"]["scores"]["AAR"][a]
        observed = compare(pair, panel, arm, cards)
        diff = sum(passed(panel[u,CANDIDATE]) - passed(panel[u,arm]) for u in pair)
        missing = [u for u in cards if u not in pair]
        baseline_if_missing_fails = diff + sum(passed(panel[u,CANDIDATE]) for u in missing)
        result[arm] = {"common": compare(common, panel, arm, cards), "maximum_pair": observed,
                       "full_31_net_pass_bounds": [baseline_if_missing_fails - len(missing), baseline_if_missing_fails]}
    failures = Counter()
    for u in cards:
        a, n, m, _, c = panel[u,CANDIDATE]
        failures["+".join(k for k, fails in (("AAR", a < n), ("MR", m > 0), ("completeness", c < 5)) if fails) or "pass"] += 1
    return {"assigned": len(cards), "new_requests": 0, "candidate_31": dict(failures), "comparisons": result}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
