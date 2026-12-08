"""Bound preference repairs from already delivered answers on the same tasks."""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import re
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "integrated_fresh_rpeval_v1"
TRACKS = ("DetailedJudge", "Figure14Judge")
ARMS = ("QAMC", "RP", "MEMADAPTER")


def scores_from_archive(research):
    """Bind the score and interpretation to the frozen, exposed 35-task roster."""
    original = run_path(str(ORIGINAL / "rationale_role_audit.py"))
    adapter = run_path(str(HERE / "role_comparison.py"))
    read, digest = original["read"], original["digest"]
    runs = research / "runs" / HERE.parent.name
    enrollment = read(runs / ORIGINAL.name / "private/FROZEN.json")
    extension = read(runs / HERE.name / "private/FROZEN.json")
    assert extension["predecessor"] == digest(enrollment) and extension["service"] == enrollment["service"]
    cards = read(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    role_map = {}
    for uid, fingerprint in enrollment["cases"]:
        card = cards[uid]
        assert digest(card) == fingerprint and card["domain"] == "RPEval"
        content = card["score_frames"][TRACKS[0]]["messages"][1]["content"]
        role_map[uid], = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", content)
        assert len(role_map[uid]) == card["positions"]
    assert len({cards[uid]["group"] for uid in role_map}) == len(role_map) == 35

    observed = {}
    for study, audit, allowed in ((ORIGINAL.name, original, ARMS[:2]), (HERE.name, adapter, ARMS[2:])):
        for track, field in zip(TRACKS, ("match", "MICRO"), strict=True):
            coded = set()
            for path in (runs / study / track / "visible").glob("*/record.json"):
                receipt = read(path)
                unit = receipt["unit"]
                uid, arm = unit["root_id"], unit["method"]
                key = (uid, track, arm)
                assert arm in allowed and uid in role_map and key not in observed
                assert receipt["status"] == "OK" and receipt["reference_config_sha256"] == enrollment["service"]
                assert digest(read(path.with_name("request.json"))) == receipt["request_sha256"]
                raw = read(path.with_name("response.json"))["answer"]
                verdict = json.JSONDecoder().raw_decode(raw[raw.index("{"):])[0]
                score, count = map(int, verdict[field].split("/"))
                assert count == len(role_map[uid])
                good, bad = (), ()
                if len(set(role_map[uid])) > 1 and 0 < score < count:
                    tag = path.parent.name[:10]
                    if study == ORIGINAL.name:
                        tag = tag.lstrip("0")
                    assert tag not in coded
                    good, bad = audit["EVIDENCE"][track][tag]
                    coded.add(tag)
                observed[key] = (score, good, bad)
            assert coded == audit["EVIDENCE"][track].keys()
    return role_map, observed


def export(research):
    role_map, observed = scores_from_archive(research)
    rows = []
    for uid, roles in role_map.items():
        cells = {track: {arm: observed[uid, track, arm] for arm in ARMS} for track in TRACKS}

        def position_key(index):
            coding = tuple((index in good, index in bad) for track in TRACKS for arm in ARMS
                           for _, good, bad in (cells[track][arm],))
            return roles[index - 1], coding

        # Reorder by role and joint coding so the package contains no original position order.
        indices = sorted(range(1, len(roles) + 1), key=position_key)
        masks = {index: 1 << offset for offset, index in enumerate(indices)}
        rows.append(dict(roles="".join(sorted(roles)), scores={
            track: {arm: [score, sum(masks[i] for i in good), sum(masks[i] for i in bad)]
                    for arm, (score, good, bad) in grades.items()}
            for track, grades in cells.items()
        }))
    return sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))


def completions(count, grade, coded):
    score, positive, negative = grade
    assert 0 <= score <= count and not positive & negative
    assert 0 <= positive < 1 << count and 0 <= negative < 1 << count
    masks = (sum(1 << bit for bit in held) for held in combinations(range(count), score))
    possible = [mask for mask in masks if not coded or (mask & positive == positive and not mask & negative)]
    assert possible
    return possible


def candidates(left, right, target, protect):
    return {b & ~a & target if not (a & ~b & protect) else 0 for a, b in product(left, right)}


def summarize(rows):
    paired = json.loads((HERE / "RESULTS.json").read_bytes())["rows"]
    assert len(rows) == len(paired) == 35
    observed = Counter((tuple(row["roles"].count(label) for label in "ABC"),
                        tuple(row["scores"][track][arm][0] for track in TRACKS for arm in ARMS))
                       for row in rows)
    expected = Counter((tuple(row["roles"][label] for label in "ABC"),
                        tuple(value for track in TRACKS for value in row["scores"][track]))
                       for row in paired)
    assert observed == expected
    out = {}
    for coded, view in ((False, "task_totals_only"), (True, "rationale_conditioned")):
        by_role = {}
        for target_roles in ("B", "C", "BC"):
            counts = {name: Counter() for name in (*TRACKS, "both")}
            for row in rows:
                roles = row["roles"]
                target = sum(1 << i for i, role in enumerate(roles) if role in target_roles)
                if not target:
                    continue
                protect = (1 << len(roles)) - 1
                masks = {track: {arm: completions(len(roles), row["scores"][track][arm], coded)
                                 for arm in ARMS} for track in TRACKS}
                for scope, tracks in [(track, (track,)) for track in TRACKS] + [("both", TRACKS)]:
                    baseline = masks[tracks[0]]["QAMC"]
                    second = [0] if len(tracks) == 1 else masks[tracks[1]]["QAMC"]
                    misses = {bool(target & ~a & ~b) for a, b in product(baseline, second)}
                    possibilities = {}
                    for arm in ARMS[1:]:
                        per_track = [candidates(masks[track]["QAMC"], masks[track][arm], target, protect)
                                     for track in tracks]
                        repairs = per_track[0] if len(tracks) == 1 else {a & b for a, b in product(*per_track)}
                        possibilities[arm] = (all(repairs), any(repairs))
                    row_count = counts[scope]
                    row_count.update(dict(assigned=1, guaranteed_miss=all(misses), possible_miss=any(misses),
                                          guaranteed_repair=any(g for g, _ in possibilities.values()),
                                          possible_repair=any(p for _, p in possibilities.values())))
                    for arm, (minimum, maximum) in possibilities.items():
                        row_count.update({arm + "_guaranteed_repair": minimum, arm + "_possible_repair": maximum})
            by_role[target_roles] = counts
        out[view] = by_role
    return out


def verify():
    artifact = json.loads((HERE / "PROTECTED_ENDPOINT.json").read_bytes())
    summary = summarize(artifact["rows"])
    if summary != artifact["summary"]:
        raise ValueError("Saved-endpoint bounds do not match the anonymous grades")
    return summary


if __name__ == "__main__":
    if len(sys.argv) == 2:
        rows = export(Path(sys.argv[1]))
        result = dict(rows=rows, summary=summarize(rows))
    else:
        result = verify()
    print(json.dumps(result, indent=2, sort_keys=True))
