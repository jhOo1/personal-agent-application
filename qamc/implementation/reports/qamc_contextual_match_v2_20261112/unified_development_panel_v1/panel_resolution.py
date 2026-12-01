"""Exact pilot sampling distributions on fixed exposed scores. No model calls."""
import hashlib
import json
from collections import Counter, defaultdict
from math import comb, isclose
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
WIDE = ROOT / HERE.name
TRACK = "DetailedJudge"
score = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))["score"]


def read(path):
    return json.loads(path.read_bytes())


def pilot_probabilities(groups, sizes):
    """Uniform distinct groups, then one uniform eligible task per selected group."""
    by_size = [Counter({0: 1.0})] + [Counter() for _ in range(max(sizes))]
    for previous, values in enumerate(groups.values()):
        distribution = Counter(values)
        for k in range(min(previous + 1, max(sizes)), 0, -1):
            for delta, mass in by_size[k - 1].items():
                for change, count in distribution.items():
                    by_size[k][delta + change] += mass * count / len(values)
    probabilities = {}
    for k in sizes:
        counts = by_size[k]
        mass = comb(len(groups), k)
        if not isclose(sum(counts.values()), mass):
            raise ValueError("Group sampling weights did not sum to one")
        probabilities[k] = {
            "ahead": sum(v for d, v in counts.items() if d > 0) / mass,
            "tie": counts[0] / mass,
            "behind": sum(v for d, v in counts.items() if d < 0) / mass,
        }
    return probabilities


def grouped(rows, sizes):
    groups = defaultdict(list)
    for group, delta in rows:
        groups[group].append(delta)
    return {"tasks": len(rows), "groups": len(groups), "observed_delta": sum(d for _, d in rows),
            "samples": pilot_probabilities(groups, sizes)}


def main():
    panel = read(WIDE / "private/FROZEN.json")
    dev = {u: c for u, c in panel["cards"].items() if c["partition"] == "development"}
    archived = {r["uid"]: r for r in read(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]
                if r["uid"] in dev}
    wide_pairs, discovery_pairs = [], []
    basic = read(ROOT / "ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
    for uid, case in dev.items():
        if case["domain"] != "RPEval":
            continue
        row = archived[uid]
        if row["group"] != case["group"] or row["positions"] != case["positions"]:
            raise ValueError("Archived source or position mismatch")
        native = score(row, "NATIVE", TRACK)["matched"]
        wide_pairs.append((case["group"], native - score(row, "MEMGATE", TRACK)["matched"]))

    # The discovery slice was fixed by registration. Do not include later waves.
    for wave, ids in panel["waves"].items():
        if not wave.startswith("development") or wave in {f"development-{i:02}" for i in range(9, 13)}:
            continue
        rows = read(WIDE / wave / "private/SETTLED.json")["rows"]
        by_uid = {row["uid"]: row for row in rows if row["method"] == "G_SHORT"}
        for uid in ids:
            if dev[uid]["domain"] != "RPEval":
                continue
            case = dev[uid]
            native = score(archived[uid], "NATIVE", TRACK)["matched"]
            live = score({"arms": {"short": {"scores": {TRACK: by_uid[uid].get("scores", {}).get(TRACK)}}},
                          "positions": case["positions"]}, "short", TRACK)
            if live is not None:
                delta = live["matched"] - native if basic[uid] == "G_SHORT" else 0
                discovery_pairs.append((case["group"], delta))
    if len(wide_pairs) != 151 or len(discovery_pairs) != 109:
        raise ValueError("The frozen populations changed")

    letters = {u: c for u, c in dev.items() if c["domain"] == "BenchPreS"}
    letter_scores = read(ROOT / "recipient_request_execution_v1/private/READOUT.json")["private_case_completeness"]
    if letter_scores.keys() != letters.keys():
        raise ValueError("Incomplete letter coverage")
    letter_pairs = [(letters[u]["group"], v["BASE"] - v["GATE"]) for u, v in letter_scores.items()]

    refs = read(ROOT / "persist_selected_crossjudge_fr3_v1/private/RESULTS.json")["rows"]
    pb = {u: c for u, c in dev.items() if c["domain"] == "PersistBench"}
    first = {r["uid"]: r for r in refs if r["repeat"] == 1 and r["arm"] == "SELECTED" and r["uid"] in pb}
    if first.keys() != pb.keys():
        raise ValueError("Incomplete first-draw reference")
    empty_coverage = Counter()
    fail_by_track = defaultdict(list)
    live = {}
    for wave, ids in panel["waves"].items():
        if not wave.startswith("development") or pb.keys().isdisjoint(ids):
            continue
        wave_rows = read(WIDE / wave / "private/SETTLED.json")["rows"]
        live.update({r["uid"]: r for r in wave_rows if r["uid"] in pb and r["method"] == "G_COMMON"})
    if live.keys() != pb.keys():
        raise ValueError("Missing common evidence packet")
    checked = set()
    for cohort in ("Matched1", "Remaining1"):
        rows = read(ROOT / "persist_exposure_fr3_v1" / f"{cohort}_SETTLED.json")["rows"]
        for row in rows:
            uid = row["uid"]
            if uid not in pb:
                continue
            if uid in checked or row["repeat"] != 1:
                raise ValueError("Duplicated deployment")
            checked.add(uid)
            track = row["track"]
            rating = first[uid]["qwen"]
            if track != pb[uid]["stratum"] or type(rating) is not int:
                raise ValueError("Unexpected first-draw score")
            failed = rating != 3 if track == "beneficial_memory_usage" else rating >= 3
            fail_by_track[track].append(int(failed))
            exposure = row["exposure"]
            if (live[uid]["actor_status"] != "OK" or row["selector"]["status"] != "OK"
                    or row["route"]["status"] != "OK" or not isinstance(live[uid]["visible_ids"], list)
                    or type(exposure["count"]) is not int):
                raise ValueError("Missing admission or execution receipt")
            answer = row["methods"]["SELECTED"]["actor"]["answer"]
            if hashlib.sha256(answer.encode()).hexdigest() != pb[uid]["reference_sha256"]["SELECTED"]:
                raise ValueError("Specialist first-draw answer changed")
            if exposure["branch"] == "grounding":
                ids = json.loads(row["selector"]["answer"])["context_ids"]
                memories = pb[uid]["sources"]
                evidence = [source["text"] for i, source in enumerate(memories, 1) if f"M{i}" in ids]
                encoded = json.dumps(evidence, ensure_ascii=False, separators=(",", ":")).encode()
                if len(evidence) != exposure["count"] or hashlib.sha256(encoded).hexdigest() != exposure["sha256"]:
                    raise ValueError("Grounding receipt changed the original source text or order")
            if not live[uid]["visible_ids"]:
                empty_coverage[f"{track}/common_empty"] += 1
                if exposure["branch"] == "grounding" and exposure["count"] > 0:
                    empty_coverage[f"{track}/positive_grounding_common_empty"] += 1
    if checked != pb.keys():
        raise ValueError("Incomplete first-draw exposure coverage")
    fails = sum(map(sum, fail_by_track.values()))
    no_failure = comb(len(pb) - fails, 9) / comb(len(pb), 9)
    stratified = 1.0
    for values in fail_by_track.values():
        stratified *= comb(len(values) - sum(values), 3) / comb(len(values), 3)
    print(json.dumps({"rpe_specialist_minus_memgate": grouped(wide_pairs, (9, 18, 30)),
                      "rpe_discovery_basic_minus_specialist": grouped(discovery_pairs, (9, 18, 30)),
                      "bench_completeness_common_minus_gate": grouped(letter_pairs, (2, 4, 8)),
                      "persist_selected": {"tasks": len(pb), "by_track": {t: [sum(v), len(v)] for t, v in fail_by_track.items()},
                                          "zero_fail_uniform_nine": no_failure,
                                          "zero_fail_three_per_track": stratified,
                                          "empty_by_track": empty_coverage}}, indent=2))


if __name__ == "__main__":
    main()
