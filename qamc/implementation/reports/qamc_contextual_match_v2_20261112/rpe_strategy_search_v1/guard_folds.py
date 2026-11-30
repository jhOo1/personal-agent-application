"""Freeze analysis-safe post-pilot folds without modifying any original assignment."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from partition import components, FOLDS, STRATA


HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
SOURCE = RUNS / "rpe_figure17_coverage_v1/private/PLAN.json"
PILOT = RUNS / HERE.name / "private/PLAN.json"
# Case-level readings used to shape the current research thread. Their entire
# connected groups are excluded from later selection and held-development scoring.
DISCUSSED = (
    "explicit/052", "explicit/147", "implicit/094", "implicit/125", "explicit/143",
)


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def eligible(source, pilot):
    cards = source["cards"]
    if digest(source) != pilot["coverage_pin"]:
        raise ValueError("Wrong parent coverage manifest")
    original = pilot["folders"]
    assignments = {u:fold for fold in FOLDS for u in original[fold]}
    if set(assignments) != set(cards) or sum(map(len, original.values())) != len(cards):
        raise ValueError("Original fold coverage changed")
    joined = components(cards, digest)
    group_of = {u:g for g,members in joined.items() for u in members}
    assert all(len({assignments[u] for u in members}) == 1 for members in joined.values())
    named = {suffix: [u for u in cards if u.endswith("/" + suffix)] for suffix in DISCUSSED}
    if any(len(members) != 1 for members in named.values()):
        raise ValueError("A documented case could not be matched uniquely")
    discussed_groups = {group_of[u] for members in named.values() for u in members}
    kept = {f: [u for u in original[f] if f == "train" or group_of[u] not in discussed_groups]
            for f in FOLDS}
    reporting = {}
    for fold, rows in kept.items():
        counts = Counter((cards[u]["stratum"], cards[u]["history_open"]) for u in rows)
        reporting[fold] = dict(
            tasks=len(rows), groups=len({group_of[u] for u in rows}),
            removed_tasks=len(original[fold])-len(rows),
            removed_groups=len({group_of[u] for u in set(original[fold])-set(rows)}),
            strata={f"{label}_{'open' if opened else 'closed'}": counts[label, opened]
                    for label,opened in STRATA},
        )
    assert kept["train"] == original["train"]
    assert set(pilot["pilot"]) <= set(kept["train"])
    assert not any(group_of[u] in discussed_groups for f in FOLDS[1:] for u in kept[f])
    guard = dict(original_pilot_pin=digest(pilot), eligible=kept, reported_case_groups=sorted(discussed_groups))
    return guard, dict(guard_sha256=digest(guard), source_sha256=digest(source),
                       original_pilot_sha256=digest(pilot), folds=reporting)


def write_frozen(path, data):
    value = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    try:
        with path.open("x") as f:
            f.write(value)
    except FileExistsError:
        if json.loads(path.read_bytes()) != data:
            raise ValueError(f"Frozen manifest differs: {path.name}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=SOURCE)
    cli.add_argument("--pilot", type=Path, default=PILOT)
    cli.add_argument("--report", type=Path, default=HERE/"ELIGIBLE_FOLDS.json")
    args = cli.parse_args()
    guard, report = eligible(json.loads(args.source.read_bytes()), json.loads(args.pilot.read_bytes()))
    write_frozen(args.pilot.parent/"ELIGIBLE_FOLDS.json", guard)
    write_frozen(args.report, report)
    print(json.dumps(report, sort_keys=True))
