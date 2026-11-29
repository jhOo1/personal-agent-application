"""Select one unchanged RPEval endpoint from two pre-generation estimator policies."""
from fractions import Fraction

TASK = "TASK_ONLY"
HISTORY = "RPR_PAPER_FULL"
THRESHOLDS = (None, Fraction(1), Fraction(3, 4), Fraction(1, 2))


def endpoint(ipe, mle, threshold=None):
    if not ipe or len(ipe) != len(mle) or set(ipe + mle) - set("ABC"):
        raise ValueError("Two valid aligned estimator policies are required")
    if "C" in ipe:
        return HISTORY
    # Only aligned support counts. Two sources are required to reopen history.
    shared = sum(i == m == "B" for i, m in zip(ipe, mle))
    if threshold is not None and shared >= 2 and shared >= threshold * len(ipe):
        return HISTORY
    return TASK
