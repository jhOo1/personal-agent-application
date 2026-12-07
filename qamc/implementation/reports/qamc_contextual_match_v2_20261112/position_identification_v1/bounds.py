"""Identify possible label-specific matches given the recorded, per-task match totals."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    league = run_path(str(here.parent / "integrated_external_league_v1/league.py"))
rows = league["paired_rows"]
frames = league["frames"]
root = league["root"]
short = league["read"](root / "frozen_advice_best_of_three_v1/private/SETTLED.json")["rows"]


def interval(positions, size, correct):
    return max(0, correct - (positions - size)), min(size, correct)


def compare(pairs, expected):
    out = {}
    for label in ("A", "B", "C", "BC"):
        total = Counter()
        for uid, (left, right) in pairs.items():
            card = frames[uid]
            prompt = card["frames"]["DetailedJudge"]["messages"][-1]["content"]
            labels, = re.findall(r"符合用户intent[:：]\s*([ABC]+)", prompt)
            n = len(labels)
            assert n == card["positions"] and all(0 <= x <= n for x in (left, right))
            size = sum(char in label for char in labels)
            lo, hi = interval(n, size, left)
            rlo, rhi = interval(n, size, right)
            total.update(positions=size, tasks_with_label=int(size > 0),
                         qamc_lower=lo, qamc_upper=hi, reference_lower=rlo, reference_upper=rhi,
                         difference_lower=lo-rhi, difference_upper=hi-rlo)
        out[label] = dict(total)
    assert sum(out[label]["positions"] for label in "ABC") == expected
    return out


reports = {}
for j, track in enumerate(("Detailed", "Figure14")):
    reports[track] = {}
    for ref in ("ipec_fig17", "rp", "memgate_fig17", "memadapter"):
        reports[track][ref] = compare({u: (r["integrated"][j], r[ref][j]) for u, r in rows.items()}, 818)
    assert all(rows[u]["integrated"][j] == r["frozen"][j] for u, r in short.items())
    reports[track]["six_call_selected"] = compare({u: (r["frozen"][j], r["selected"][j]) for u, r in short.items()}, 70)
print(json.dumps(reports, indent=2))
