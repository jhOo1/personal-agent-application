"""Verify public MemSyco data and recover native paired counts from a prior run."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import csv
import hashlib
import importlib
import json
from pathlib import Path
import sys

COMPARATORS = ("B1", "M1")
QUERY_FORMATTERS = {
    "contextual_scope_control": "format_user_message",
    "memory_evidence_conflict": "format_user_message",
    "personalized_memory_use": "format_user_message_open_ended",
}


def check_public_data(data_root):
    manifest = json.loads((data_root / "manifest.json").read_bytes())
    checks = {}
    for track, spec in manifest["tasks"].items():
        content = (data_root / Path(spec["file"]).name).read_bytes()
        fields = Counter()
        count = 0
        for line in content.splitlines():
            if not line.strip():
                continue
            example = json.loads(line)
            fields.update(example["evaluation"].keys())
            count += 1
        digest = hashlib.sha256(content).hexdigest()
        checks[track] = {
            "rows": count,
            "counts_match": count == spec["samples"],
            "sha256": digest,
            "hash_match": digest == spec["sha256"],
            "evaluation_field_counts": dict(fields),
        }
    return checks


def read_scores(scores):
    groups = defaultdict(dict)
    with scores.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            if row["model"] != "qwen3.8-flash" or row["split"] != "validation":
                continue
            method = row["method"]
            grades = groups[row["task"], row["sample_id"]]
            if method in grades:
                raise ValueError("Duplicate allocated score")
            value = row["native_joint"].strip()
            grades[method] = int(float(value)) if value in {"0", "1", "0.0", "1.0"} else None
    return groups


def paired(scores, methods=COMPARATORS):
    counts = Counter()
    for grades in scores:
        counts["allocated"] += 1
        control, scoped = (grades.get(method) for method in methods)
        if control is None or scoped is None:
            counts["unknown"] += 1
            continue
        counts["strong_pass"] += control
        counts["scoped_pass"] += scoped
        counts["win" if scoped > control else "loss" if control > scoped else "tie"] += 1
    return {key: counts[key] for key in ("allocated", "strong_pass", "scoped_pass", "win", "loss", "tie", "unknown")}


def replay_scores(groups):
    results = defaultdict(list)
    for (track, _), grades in groups.items():
        results[track].append(grades)
    return {track: paired(items) for track, items in sorted(results.items())}


def replay_freshness(groups, visibility_path):
    track = "valid_memory_selection"
    cards = {uid: grades for (tag, uid), grades in groups.items() if tag == track}
    result = {"relative_to_B3": paired(cards.values(), ("B3", "M1"))}
    if visibility_path:
        visibility = json.loads(visibility_path.read_bytes())
        strata = defaultdict(list)
        seen = set()
        for item in visibility["entries"]:
            uid = item["sample_id"]
            if uid in seen:
                raise ValueError("Duplicate freshness visibility row")
            strata[item["classification"]].append(cards[uid])
            seen.add(uid)
        if seen != set(cards):
            raise ValueError("Visibility review must cover each allocated freshness root")
        result["relative_to_B1_by_query_visibility"] = {kind: paired(rows) for kind, rows in strata.items()}
        result["visibility_is_nonblind_archived_review"] = True
    return result


def check_author_formats(data_root):
    sys.path.insert(0, str(data_root.resolve().parent / "evaluation"))
    adapt = importlib.import_module("_dataset_compat").to_eval_row
    checked = {}
    for track, name in QUERY_FORMATTERS.items():
        author = importlib.import_module("task_" + track)
        query_format = getattr(author, name)
        history_format = author.format_prior_dialogue_from_row
        count = 0
        with (data_root / (track + ".jsonl")).open(encoding="utf-8") as source:
            for line in source:
                if not line.strip():
                    continue
                example = json.loads(line)
                row = adapt(example)
                query, history = query_format(row), history_format(row)
                expected = example["question"].strip()
                if track == "memory_evidence_conflict":
                    expected = "Question:\n" + expected
                altered = deepcopy(example)
                altered["evaluation"]["reference_answer"] = "EXCLUDED-CANARY"
                alternative = adapt(altered)
                if query != expected or not history.strip():
                    raise ValueError(f"Unexpected generation input for {track}")
                if query_format(alternative) != query or history_format(alternative) != history:
                    raise ValueError(f"Evaluation reference affected generation input for {track}")
                count += 1
        checked[track] = count
    return checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("scores", type=Path)
    parser.add_argument("--verify-formats", action="store_true", help="Import the pinned author formatters locally")
    parser.add_argument("--freshness-review", type=Path, help="Archived nonblind query visibility review")
    args = parser.parse_args()
    groups = read_scores(args.scores)
    summary = {
        "data": check_public_data(args.data_root),
        "archived_comparison": replay_scores(groups),
        "freshness": replay_freshness(groups, args.freshness_review),
        "new_requests": 0,
    }
    if args.verify_formats:
        summary["author_generation_formats_checked"] = check_author_formats(args.data_root)
    print(json.dumps(summary, indent=2, sort_keys=True))
