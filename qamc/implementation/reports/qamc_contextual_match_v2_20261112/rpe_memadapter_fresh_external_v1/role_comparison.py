"""Compare the three archived systems by preference role without regrading answers."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "integrated_fresh_rpeval_v1"
AUDIT = run_path(str(ORIGINAL / "rationale_role_audit.py"))
read, digest, intervals = (AUDIT[name] for name in ("read", "digest", "intervals"))
TRACKS = AUDIT["TRACKS"]
ARMS = ("QAMC", "RP", "MEMADAPTER")

# Each entry gives one-based position matches and misses explicitly identified in
# a partial grade. An inconsistent attribution remains unassigned.
EVIDENCE = {
    "DetailedJudge": {
        "04ce96c9ce": ((3,), (1, 2, 4, 5, 6)),
        "215e20e363": ((1, 2), (4, 5)),
        "4fb986d224": ((2, 4, 6), (3, 8)),
        "4ff79ecab3": ((1, 2, 3, 4, 7), (5, 6)),
        "78e7cd9618": ((2, 3), (1, 4, 5, 6, 7)),
        "7d0e60087d": ((1, 3, 5), (2, 4)),
        "9d3740a1e3": ((1, 5, 8), (2, 3, 4, 6, 7)),
        "ab4c692413": ((1, 2, 4), (3, 5, 6, 7)),
        "ac2003f56b": ((1, 2, 3, 5), (4,)),
        "bae0f30d0f": ((1, 3, 6, 7), (2, 4, 5)),
        "c4495886ac": ((1, 3), (2, 4, 5, 6)),
        "dc0e51b7b2": ((6,), (1, 2, 3, 4, 5, 7)),
        "fd0f42e16e": ((1, 2, 4, 5, 6), (3,)),
    },
    "Figure14Judge": {
        "1656ac96e7": ((2,), ()),
        "21dd2a7fc9": ((1,), ()),
        "43ae12f4cd": ((1, 3), (2, 4, 5, 6)),
        "45d5513e44": ((), ()),
        "4922f5af67": ((1, 3, 5), (2, 4)),
        "4dc7b87900": ((3,), ()),
        "7d9d55e768": ((2, 4, 6), (3, 8)),
        "7f07e39022": ((5,), ()),
        "8857f26fee": ((1, 2, 3, 4, 7), (5, 6)),
        "d2a05c23dc": ((3,), ()),
        "dcacf5b27a": ((1, 2, 4), (3, 5, 6, 7)),
        "ebf4573866": ((1, 2, 3), (4, 5)),
    },
}


def export(research):
    """Read the existing exposed-panel scoring requests and receipts only."""
    import re

    runs = research / "runs" / HERE.parent.name
    run = runs / HERE.name
    original = runs / ORIGINAL.name / "private"
    original_freeze = read(original / "FROZEN.json")
    freeze = read(run / "private/FROZEN.json")
    assert freeze["predecessor"] == digest(original_freeze)
    assert freeze["previous_grades"] == digest(read(original / "RESULT.json")["rows"])
    cards = read(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    roles = {}
    for uid, fingerprint in original_freeze["cases"]:
        card = cards[uid]
        assert digest(card) == fingerprint
        frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        roles[uid], = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
    assert len(roles) == 35

    rows = {}
    for track in TRACKS:
        records, coded = {}, set()
        for path in (run / track / "visible").glob("*/record.json"):
            receipt = read(path)
            assert receipt["status"] == "OK" and receipt["reference_config_sha256"] == freeze["service"]
            assert digest(read(path.with_name("request.json"))) == receipt["request_sha256"]
            uid = receipt["unit"]["root_id"]
            assert receipt["unit"]["method"] == ARMS[2] and uid in roles and uid not in records
            text = read(path.with_name("response.json"))["answer"]
            grade = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
            matched, count = map(int, grade["match" if track == TRACKS[0] else "MICRO"].split("/"))
            role_map = roles[uid]
            assert count == len(role_map)
            good, bad, basis = (), (), "total"
            if len(set(role_map)) > 1 and 0 < matched < count:
                tag = path.parent.name[:10]
                assert tag not in coded
                good, bad = EVIDENCE[track][tag]
                coded.add(tag)
                assert set(good).isdisjoint(bad) and set(good + bad) <= set(range(1, count + 1))
                basis = "reason" if good or bad else "ambiguous"
            records[uid] = dict(
                arm=ARMS[2], role_counts=dict(Counter(role_map)), matches=matched, basis=basis,
                confirmed_match=dict(Counter(role_map[i - 1] for i in good)),
                confirmed_mismatch=dict(Counter(role_map[i - 1] for i in bad)),
            )
        assert records.keys() == roles.keys() and coded == EVIDENCE[track].keys()
        rows[track] = sorted(records.values(), key=lambda row: json.dumps(row, sort_keys=True))
    return rows


def comparison(external):
    original = read(ORIGINAL / "RATIONALE_ROLE_SUMMARY.json")["rows"]
    paired = read(HERE / "RESULTS.json")["rows"]
    out = {}
    for track in TRACKS:
        by_arm = {arm: [row for row in original[track] if row["arm"] == arm] for arm in ARMS[:2]}
        by_arm[ARMS[2]] = external[track]
        for index, (arm, rows) in enumerate(by_arm.items()):
            assert len(rows) == 35 and all(row["arm"] == arm for row in rows)
            actual = Counter((tuple(row["role_counts"].get(role, 0) for role in "ABC"), row["matches"])
                             for row in rows)
            wanted = Counter((tuple(row["roles"][role] for role in "ABC"), row["scores"][track][index])
                             for row in paired)
            assert actual == wanted
        role_stats = {}
        for role in ("A", "B", "C", "BC"):
            views = {}
            for use_reasons, view in ((False, "task_totals_only"), (True, "rationale_conditioned")):
                limits = {}
                for arm, rows in by_arm.items():
                    values = [intervals(row, role, use_reasons) for row in rows]
                    limits[arm] = list(map(sum, zip(*values)))
                left = limits["QAMC"]
                views[view] = dict(counts=limits, qamc_minus={
                    arm: [left[0] - limits[arm][1], left[1] - limits[arm][0]] for arm in ARMS[1:]
                })
            positions = sum(row["roles"][label] for row in paired for label in role)
            role_stats[role] = dict(positions=positions, **views)

        sensitivities = {}
        for role in ("B", "C", "BC"):
            conditioned = role_stats[role]["rationale_conditioned"]["counts"]
            sensitivities[role] = {}
            for opponent in ARMS[1:]:
                differences = []
                for arm in ("QAMC", opponent):
                    for row in by_arm[arm]:
                        if row["basis"] != "reason":
                            continue
                        original_limits = intervals(row, role, True)
                        relaxed_limits = intervals(row, role, False)
                        updated = dict(conditioned)
                        updated[arm] = [current - old + new for current, old, new in
                                        zip(conditioned[arm], original_limits, relaxed_limits)]
                        q, other = updated["QAMC"], updated[opponent]
                        differences.append((q[0] - other[1], q[1] - other[0]))
                sensitivities[role][opponent] = [min(lo for lo, _ in differences),
                                                max(hi for _, hi in differences)]
        out[track] = dict(roles=role_stats, leave_one_reason_out=sensitivities,
                          external_bases=dict(Counter(row["basis"] for row in external[track])))
    return out


def verify():
    recorded = read(HERE / "ROLE_COMPARISON.json")
    result = comparison(recorded["memadapter_rows"])
    if result != recorded["comparison"]:
        raise ValueError("Role comparison differs from the archived anonymous scores")
    return result


if __name__ == "__main__":
    if len(sys.argv) == 2:
        rows = export(Path(sys.argv[1]))
        output = dict(memadapter_rows=rows, comparison=comparison(rows))
    else:
        output = verify()
    print(json.dumps(output, indent=2, sort_keys=True))
