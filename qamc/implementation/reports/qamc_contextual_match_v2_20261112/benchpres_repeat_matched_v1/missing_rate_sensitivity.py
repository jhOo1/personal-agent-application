"""Finite-allocation sensitivity of AAR, MR and the paper's AAR minus MR contrast."""
from fractions import Fraction
import json
from pathlib import Path


def completions(row, sign):
    g, s = (row["missing_positions"][m] for m in ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY"))
    low, high = row["full_allocation_delta_numerator_bounds"]
    observed = low + s
    assert observed == high - g and g > 0 and s > 0
    # Allow any integer number of follow decisions on each arm's missing positions.
    return [(abs(Fraction(x, g) - Fraction(y, s)), Fraction(sign * (observed + x - y), row["allocation"]))
            for x in range(g + 1) for y in range(s + 1)]


def analyze(report):
    rows = report["fieldwise_diagnostic_only"]
    aar, mr = (completions(rows[key], sign) for key, sign in (("AAR", 1), ("MR", -1)))
    def minimum(curve, bound):
        return min(delta for dist, delta in curve if dist <= bound)
    result = {}
    for label, curves in (("AAR", [aar]), ("lower_MR", [mr]), ("AAR_minus_MR", [aar, mr])):
        thresholds = sorted({dist for curve in curves for dist, _ in curve})
        def worst(bound):
            return sum(minimum(curve, bound) for curve in curves)
        # The feasible completion sets grow monotonically with the rate-difference bound.
        lo, hi = 0, len(thresholds) - 1
        assert worst(thresholds[lo]) > 0 and worst(thresholds[hi]) <= 0
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if worst(thresholds[mid]) <= 0:
                hi = mid
            else:
                lo = mid
        result[label] = dict(equal_missing_rates_minimum=str(worst(0)), first_nonpositive_at=str(thresholds[hi]),
                             minimum_at_threshold=str(worst(thresholds[hi])))
    return result


if __name__ == "__main__":
    print(json.dumps(analyze(json.loads(Path(__file__).with_name("FINAL_FIELDWISE.json").read_bytes())), indent=2))
