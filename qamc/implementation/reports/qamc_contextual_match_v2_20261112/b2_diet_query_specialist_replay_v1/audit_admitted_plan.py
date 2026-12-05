"""Reconcile paired writer payloads and count completed calls in the development archive."""
import argparse
from collections import Counter
import json
import re
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def records(run, stage):
    for path in sorted((run / stage / "visible").glob("*/record.json")):
        yield path, read(path)


def directly_parsed_scores(run, stage):
    field = "match" if stage == "DetailedJudge" else "MICRO"
    scores = {}
    for path, receipt in records(run, stage):
        if receipt["status"] != "OK":
            continue
        answer = read(path.with_name("response.json"))["answer"]
        try:
            value = json.loads(answer)[field]
        except (json.JSONDecodeError, KeyError, TypeError):
            continue
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]+/[0-9]+", value):
            continue
        hits, total = map(int, value.split("/"))
        if 0 <= hits <= total and total:
            unit = receipt["unit"]
            scores[unit["root_id"], unit["method"]] = (hits, total)
    return scores


def repeat_comparison(old, new, roster):
    comparison = {}
    for stage in ("DetailedJudge", "Figure14Judge"):
        prior = directly_parsed_scores(old, stage)
        current = directly_parsed_scores(new, stage)
        cell = Counter()
        for uid in roster:
            rows = [prior.get((uid, "ordinary")), current.get((uid, "ordinary")),
                    current.get((uid, "scoped"))]
            if any(row is None for row in rows):
                continue
            if len({n for _, n in rows}) != 1:
                raise ValueError("Grade denominators disagree")
            cell["tasks"] += 1
            cell["positions"] += rows[0][1]
            for key, (hits, _) in zip(("prior_ordinary", "fresh_ordinary", "without_plan"), rows):
                cell[key] += hits
        comparison[stage] = dict(cell)
    return comparison


def paired_track_directions(run, roster):
    tracks = [directly_parsed_scores(run, stage) for stage in ("DetailedJudge", "Figure14Judge")]
    counts = Counter()
    net = [0, 0]
    for uid in sorted(roster):
        if any((uid, arm) not in track for track in tracks for arm in ("scoped", "ordinary")):
            continue
        changes = []
        for track in tracks:
            new, old = (track[uid, arm] for arm in ("scoped", "ordinary"))
            if new[1] != old[1]:
                raise ValueError("Inconsistent paired denominators")
            changes.append(new[0] - old[0])
        key = "/".join("gain" if d > 0 else "loss" if d < 0 else "tie" for d in changes)
        counts[key] += 1
        for i, d in enumerate(changes):
            net[i] += d
    return dict(tasks=sum(counts.values()), directions=dict(sorted(counts.items())), net=net)


def audit(root):
    old = root / "admitted_alternative_writer_v1"
    new = root / "admitted_plan_ablation_v1"
    settlement = read(new / "private/SETTLED.json")
    original = {r["unit"]["root_id"]: read(p.with_name("request.json"))
                for p, r in records(old, "Writer") if r["unit"]["method"] == "ordinary"}
    if len(original) != 25:
        raise ValueError("Unexpected source-group count")
    frames = read(root / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    denominators = {uid: frames[uid]["positions"] for uid in original}
    bounds = {}
    for stage in ("DetailedJudge", "Figure14Judge"):
        scores = directly_parsed_scores(new, stage)
        low = high = 0
        for uid, n in denominators.items():
            intervals = {}
            for arm in ("ordinary", "scoped"):
                score = scores.get((uid, arm))
                if score is not None and score[1] != n:
                    raise ValueError("Grade differs from original task denominator")
                intervals[arm] = (0, n) if score is None else (score[0], score[0])
            low += intervals["scoped"][0] - intervals["ordinary"][1]
            high += intervals["scoped"][1] - intervals["ordinary"][0]
        bounds[stage] = dict(assigned_positions=sum(denominators.values()), low=low, high=high)
    observed = set()
    sizes = []
    counts = {}
    tokens = 0
    unknown_usage = 0
    for stage in settlement["dispatch"]:
        status = Counter()
        for p, r in records(new, stage):
            status[r["status"]] += 1
            usage = (r.get("usage") or {}).get("total_tokens")
            if type(usage) is int:
                tokens += usage
            else:
                unknown_usage += 1
            if stage != "Writer":
                continue
            uid, arm = r["unit"]["root_id"], r["unit"]["method"]
            expected = json.loads(json.dumps(original[uid]))
            if arm == "scoped":
                message = expected["messages"][1]
                packet = json.loads(message["content"])
                if not packet["history"] or not packet.pop("task_expert"):
                    raise ValueError("Writer lacks admitted evidence or plan")
                new_body = json.dumps(packet, ensure_ascii=False)
                sizes.append(len(message["content"]) - len(new_body))
                message["content"] = new_body
            if expected != read(p.with_name("request.json")) or (uid, arm) in observed:
                raise ValueError("Writer request differs from its frozen arm")
            observed.add((uid, arm))
        counts[stage] = dict(status)
    if observed != {(uid, arm) for uid in original for arm in ("ordinary", "scoped")}:
        raise ValueError("Incomplete writer request accounting")
    return dict(groups=len(original), paired_tracks=paired_track_directions(new, original),
                directly_parsed_full_assignment_bounds=bounds,
                directly_parsed_three_draws=repeat_comparison(old, new, original),
                physical_status=counts, known_tokens=tokens,
                unknown_usage=unknown_usage, removed_characters=[min(sizes), max(sizes)],
                **settlement)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development_runs", type=Path)
    print(json.dumps(audit(parser.parse_args().development_runs), indent=2))
