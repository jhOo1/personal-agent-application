"""Export anonymous first-draw scores from restored private receipts without model calls."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from public_replay import replay


HERE = Path(__file__).resolve().parent


def main():
    trial = run_path(str(HERE / "trial.py"))
    trial["reconcile"].__globals__["fresh"] = run_path(
        str(HERE.parent / "benchpres_fresh_external_extension_v1/trial.py")
    )
    rows, groups, edits = trial["reconcile"]()
    renderer_targets = {(row["uid"], row["method"])
                        for row in trial["settled"]("benchpres_compiled_render_v1")["rows"]}
    profiles = defaultdict(list)
    observed_edits = Counter()
    for uid, (cohort, scores) in rows.items():
        method = "archive0" if cohort == "archive" else "fresh"
        rendered = (uid, method) in renderer_targets
        if rendered:
            observed_edits[cohort] += 1
        profiles[groups[uid]].append(dict(
            cohort=cohort, rendered=rendered,
            scores={arm: None if cell is None else {
                key: int(value) if key == "joint" else value
                for key, value in trial["measure"](cell).items()
            } for arm, cell in scores.items()},
        ))

    def numeric_key(value):
        return json.dumps(value, sort_keys=True)

    anonymous = sorted((sorted(profile, key=numeric_key) for profile in profiles.values()),
                       key=numeric_key)
    expected = json.loads((HERE / "SUMMARY.json").read_bytes())
    if observed_edits != edits or replay(anonymous) != expected:
        raise ValueError("Anonymous export differs from the pinned reconciliation")
    print(json.dumps(anonymous, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
