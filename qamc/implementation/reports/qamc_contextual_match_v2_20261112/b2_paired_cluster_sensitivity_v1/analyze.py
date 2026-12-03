"""Recompute both development-panel cluster sensitivities from anonymous group totals."""
import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEED = 20261203
DRAWS = 10_000
TRACKS = ("DetailedJudge", "Figure14Judge")


def rounded(number):
    return round(float(number), 3)


def summarize(panels):
    # Axes are groups, then [paired tasks, positions, Detailed delta, Figure14 delta].
    totals = panels.sum(axis=0)
    if len(panels) < 2 or np.any(panels[:, 1] <= 0) or np.any(panels[:, 0] <= 0):
        raise ValueError("Every resampled group must have paired support")
    rng = np.random.Generator(np.random.PCG64(SEED))
    counts = rng.integers(len(panels), size=(DRAWS, len(panels)))
    boot = panels[counts].sum(axis=1)
    omitted = totals - panels
    tracks = {}
    for col, track in enumerate(TRACKS, 2):
        interval = np.quantile(100 * boot[:, col] / boot[:, 1], [0.025, 0.975], method="linear")
        loo = 100 * omitted[:, col] / omitted[:, 1]
        tracks[track] = {
            "net_matched_positions": int(totals[col]),
            "position_weighted_delta_pp": rounded(100 * totals[col] / totals[1]),
            "equal_group_delta_pp": rounded(np.mean(100 * panels[:, col] / panels[:, 1])),
            "omit_one_group_range_pp": [rounded(loo.min()), rounded(loo.max())],
            "percentile_interval_pp": [rounded(v) for v in interval],
        }
    return {"groups": len(panels), "paired_tasks": int(totals[0]), "paired_positions": int(totals[1]),
            "tracks": tracks}


def analyze():
    inp = json.loads((HERE / "PAIRED_GROUPS.json").read_bytes())
    if inp["columns_per_opponent"] != ["paired_tasks", "paired_positions", "detailed_match_delta",
                                       "figure14_match_delta"]:
        raise ValueError("Unknown input schema")
    rows = inp["groups"]
    if sorted(r["task_group"] for r in rows) != list(range(1, len(rows) + 1)):
        raise ValueError("Task groups must have unique sequential IDs")
    out = {"seed": SEED, "resamples": DRAWS, "unit": "percentage points", "panels": {}}
    for arm in ("RPR_PAPER_FULL", "RELEASED_MEMADAPTER"):
        comparisons = {}
        for grouping in ("task_group", "source_group"):
            groups = {}
            for row in rows:
                values = row[arm]
                if (len(values) != 4 or any(type(x) is not int for x in values)
                        or not 0 < values[0] <= values[1] or max(map(abs, values[2:])) > values[1]):
                    raise ValueError("Inconsistent paired group counts")
                key = row[grouping]
                if key not in groups:
                    groups[key] = np.zeros(4, dtype=np.int64)
                groups[key] += values
            panels = np.array([groups[i] for i in sorted(groups)])
            comparisons[grouping] = summarize(panels)
        out["panels"][arm] = comparisons
    return out


def verify(result):
    if result != json.loads((HERE / "RESULTS.json").read_bytes()):
        raise ValueError("Saved analysis differs from recomputation")
    archive = HERE.parent / "b2_packet_state_policy_v1"
    external = json.loads((archive / "EXTERNAL.json").read_bytes())["RPEval"]["candidate_opponent_pairs"]
    old = json.loads((archive / "OPPONENT_STRATA.json").read_bytes())["RPR_PAPER_FULL"]["all_paired"]
    for arm, groupings in result["panels"].items():
        expected = external[arm]["common_across_tracks"]
        for grouping, panel in groupings.items():
            if (panel["paired_tasks"], panel["paired_positions"]) != (expected["tasks"], expected["positions"]):
                raise ValueError("Common denominator differs from published pair")
            for track, values in panel["tracks"].items():
                scores = expected["scores"][track]
                difference = scores["CONSENSUS_EMPTY_NATIVE"]["Match"][0] - scores[arm]["Match"][0]
                if values["net_matched_positions"] != difference:
                    raise ValueError("Match difference differs from published pair")
                if arm == "RPR_PAPER_FULL" and grouping == "source_group":
                    legacy = old[track]
                    if (panel["groups"] != legacy["groups"]
                            or values["equal_group_delta_pp"] != rounded(100 * legacy["equal_source_mean_delta"])
                            or values["omit_one_group_range_pp"] !=
                            [rounded(100 * v) for v in legacy["omit_one_source_delta_range"]]):
                        raise ValueError("Historical source-group equivalence check failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Verify saved results and public reference totals")
    if cli.parse_args().check:
        verify(analyze())
        print("Verified both paired panels, both groupings, both rubrics and the prior RP sensitivity.")
    else:
        print(json.dumps(analyze(), ensure_ascii=False, indent=2))
