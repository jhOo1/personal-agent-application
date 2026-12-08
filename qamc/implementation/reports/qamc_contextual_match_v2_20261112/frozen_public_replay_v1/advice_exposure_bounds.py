"""Bind writer exposure and graded behavior on the frozen RPEval development panel."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path

HERE = Path(__file__).resolve().parent
STATES = ("empty_personas", "verbatim", "other")
TRACKS = ("detailed", "figure14")


def export(ctx):
    """Reuse the exact final-writer request verification from the exposure audit."""
    with redirect_stdout(StringIO()):
        exposure = run_path(str(HERE.parent / "integrated_preference_gaps_v1/exposure.py"))
    rows = []
    for uid, scores in ctx["paired_rows"].items():
        card = ctx["cards"][uid]
        assert ctx["rescue"]["cards"][uid]["partition"] == "development"
        content = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        roles, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", content)
        empty, flags = exposure["writer_state"][uid]
        counts = {role: dict.fromkeys(STATES, 0) for role in "ABC"}
        for role, visible in zip(roles, flags, strict=True):
            state = "verbatim" if visible else "empty_personas" if empty else "other"
            counts[role][state] += 1
        rows.append(dict(counts=counts, scores=scores["integrated"]))
    return sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))


def summarize(rows):
    """Bound the number of matches in each role and exposure category."""
    paired = json.loads((HERE / "ADVICE_ROLE_ROWS.json").read_bytes())
    observed = Counter(tuple(sum(row["counts"][role].values()) for role in "ABC") + tuple(row["scores"])
                       for row in rows)
    expected = Counter(tuple(row[:5]) for row in paired)
    assert len(rows) == len(paired) == 150 and observed == expected
    for row in rows:
        assert set(row["counts"]) == set("ABC")
        assert all(set(cells) == set(STATES) and all(type(n) is int and n >= 0 for n in cells.values())
                   for cells in row["counts"].values())
        n = sum(sum(cells.values()) for cells in row["counts"].values())
        assert len(row["scores"]) == 2 and all(type(m) is int and 0 <= m <= n for m in row["scores"])
    result = {}
    for role in ("A", "B", "C", "BC"):
        result[role] = {}
        for state in STATES:
            positions, lower, upper, both_lower, both_upper = 0, [0, 0], [0, 0], 0, 0
            for row in rows:
                n = sum(sum(cells.values()) for cells in row["counts"].values())
                size = sum(row["counts"][label][state] for label in role)
                limits = [(max(0, m - (n - size)), min(m, size)) for m in row["scores"]]
                for index, (lo, hi) in enumerate(limits):
                    lower[index] += lo
                    upper[index] += hi
                positions += size
                both_lower += max(0, sum(lo for lo, _ in limits) - size)
                both_upper += min(hi for _, hi in limits)
            result[role][state] = dict(positions=positions, matches={
                **{track: [lo, hi] for track, lo, hi in zip(TRACKS, lower, upper, strict=True)},
                "both": [both_lower, both_upper],
            })
    return result


def verify():
    artifact = json.loads((HERE / "ADVICE_EXPOSURE_BOUNDS.json").read_bytes())
    result = summarize(artifact["rows"])
    if result != artifact["summary"]:
        raise ValueError("Exposure and Match bounds differ from the anonymous evidence")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
