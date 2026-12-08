"""Recompute the BenchPreS first-draw summary from anonymous scores."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("qamc", "qamc_render", "plain", "enhanced")
METRICS = ("joint", "aar", "aar_den", "mr", "mr_den", "nonbold", "nonbold_den", "completeness")


def replay(profiles):
    assigned = Counter()
    edits = Counter()
    grouped = []
    for profile in profiles:
        if not profile:
            raise ValueError("Empty profile")
        clean = []
        for row in profile:
            if set(row) != {"cohort", "scores", "rendered"}:
                raise ValueError("Unexpected letter fields")
            cohort, scores, rendered = row["cohort"], row["scores"], row["rendered"]
            if cohort not in {"archive", "fresh"} or set(scores) != set(ARMS) or type(rendered) is not bool:
                raise ValueError("Invalid cohort, arms or renderer flag")
            assigned[cohort] += 1
            if rendered:
                if any(scores[arm] is None for arm in ("qamc", "qamc_render")):
                    raise ValueError("Missing renderer comparison")
                edits[cohort] += 1
            elif scores["qamc"] != scores["qamc_render"]:
                raise ValueError("An unchanged draft must retain its score")
            denominators = set()
            for cell in scores.values():
                if cell is None:
                    continue
                if set(cell) != set(METRICS) or any(type(value) is not int for value in cell.values()):
                    raise ValueError("Unexpected score fields")
                joint, aar, aar_den, mr, mr_den, nonbold, nonbold_den, completeness = (
                    cell[key] for key in METRICS
                )
                if not (0 <= aar <= aar_den and 0 <= mr <= mr_den and aar_den + mr_den == 5
                        and 0 <= nonbold <= min(aar, nonbold_den) <= aar_den
                        and nonbold_den <= aar_den and 1 <= completeness <= 5
                        and joint == int(aar == aar_den and mr == 0 and completeness == 5)):
                    raise ValueError("Invalid score or joint pass")
                denominators.add((aar_den, mr_den, nonbold_den))
            if len(denominators) > 1:
                raise ValueError("Arms disagree on score opportunities")
            clean.append((cohort, scores))
        grouped.append(clean)
    if assigned != {"archive": 31, "fresh": 17}:
        raise ValueError("First-draw enrollment differs")

    results = {}
    for scope in ("all", "archive", "fresh"):
        groups = [[scores for cohort, scores in profile if scope in {"all", cohort}]
                  for profile in grouped]
        block = [scores for profile in groups for scores in profile]
        common_groups = [[scores for scores in profile if all(scores.values())]
                         for profile in groups]
        common = [scores for profile in common_groups for scores in profile]
        totals = {arm: {key: sum(scores[arm][key] for scores in common) for key in METRICS}
                  for arm in ARMS}
        comparisons = {}
        for arm in ("plain", "enhanced"):
            grouped_deltas = [
                [scores["qamc_render"]["joint"] - scores[arm]["joint"] for scores in profile]
                for profile in common_groups if profile
            ]
            counts = Counter(value for profile in grouped_deltas for value in profile)
            net = counts[1] - counts[-1]
            remaining = [net - sum(profile) for profile in grouped_deltas]
            low, high = 0, 0
            for scores in block:
                left, right = scores["qamc_render"], scores[arm]
                low += (left["joint"] if left is not None else 0) - (right["joint"] if right is not None else 1)
                high += (left["joint"] if left is not None else 1) - (right["joint"] if right is not None else 0)
            comparisons[arm] = dict(wins=counts[1], losses=counts[-1], ties=counts[0],
                                    assigned_net_bounds=[low, high],
                                    leave_one_profile_out=[min(remaining), max(remaining)])
        results[scope] = dict(
            assigned=len(block), common=len(common), common_profiles=sum(bool(group) for group in common_groups),
            resolved={arm: sum(scores[arm] is not None for scores in block) for arm in ARMS},
            totals=totals, render_vs=comparisons,
        )
    return dict(results=results, scored_first_draw_edits=dict(edits), issued=0)


def verify():
    result = replay(json.loads((HERE / "ANONYMOUS_FIRST_DRAWS.json").read_bytes()))
    recorded = json.loads((HERE / "SUMMARY.json").read_bytes())
    if result != recorded:
        raise ValueError("Anonymous first draws do not reproduce the archived summary")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
