"""Compact contrasts for the manuscript. No live requests or prefix results."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
import math
from pathlib import Path
from analyze import FINAL, METHODS, PROFILES, require, summarize


def signed(number):
    value = Decimal(str(number)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return format(value if value else abs(value), '.1f')


def summary(data):
    """Recheck counts, including the distinction between drafts and deliveries."""
    require(data.get("scope") == FINAL, "Need all three verified rounds")
    full = summarize(data)["panels"]["all-rounds"]
    audit = full["writer_check"]
    require(sum(audit.values()) == 468, "Missing comparisons")
    # Compare to the outcome codes directly, independent of interval arithmetic.
    by_round = []
    for grid in data["rounds"]:
        cells = [col for line in grid for col in line.split()[:-1]]
        valid = [triple for triple in cells if not set(triple) & set("x?")]
        by_round.append(dict(
            common=len(valid), delivered_passes=[sum(c[i] in "Pp" for c in valid)
                                                 for i in range(len(METHODS))],
            exhausted=[sum(c[i] == "x" for c in cells) for i in range(len(METHODS))]))
    for route, tag in (("compiled", "C"), ("delegated", "G"), ("all", "")):
        cells = [col for grid in data["rounds"] for line in grid
                 for col, profile in zip(line.split()[:-1], PROFILES, strict=True)
                 if profile.startswith(tag)]
        for endpoint, passcodes in (("Joint", "p"), ("waive-bold", "pw")):
            group = full[endpoint][route]
            require(len(cells) == group["assigned"], "Unexpected assignment count")
            for i, name in enumerate(METHODS):
                counts = Counter(c[i] for c in cells)
                low = sum(counts[k] for k in passcodes)
                high = len(cells) - sum(counts[k] for k in "fwp" if k not in passcodes)
                require(group["methods"][name]["draft"] == [low, high], "Draft mismatch")
    return full, by_round


def check_settlement(data, report):
    """Independent three-way matched comparison against delivery replay."""
    full, checks = summary(data)
    require(not report["open_rounds"] and len(report["rounds"]) == 3, "Open rounds")
    require(all(v["unverified"] == 0 for v in full["Joint"]["all"]["methods"].values()),
            "Some delivered drafts could not be verified")
    for i, record in enumerate(checks, 1):
        comparison = report["rounds"][str(i)]
        require(comparison["paired"] == record["common"], "Matched count mismatch")
        for j, name in enumerate(METHODS):
            original = comparison["methods"][name.upper()]
            require(original["totals"]["joint"] == record["delivered_passes"][j],
                    "Matched successes differ")
            require(original["valid"] == 390 - record["exhausted"][j], "Coverage differs")
    return full


def table(full):
    """Each plotted contrast is in percentage points on the same linear axis."""
    rows = []
    contrasts = []
    for group, title in (("compiled", "Direct"), ("delegated", "Model"), ("all", "All")):
        for metric, label in (("Joint", title), ("waive-bold", "")):
            line = [label]
            for name in ("Des2Gen", "Selectivity"):
                pair = full[metric][group]["QAMC_minus"][name]
                lo, hi = pair["pp"]
                left, right = pair["cluster95_pp"]
                lower, upper = min(left, lo), max(right, hi)
                contrasts.extend([lower, upper])
                line.append((left, right, lo, hi))
            rows.append(line)
    # A common scale, including at least a 5-point margin around zero.
    step = 10
    start = min(-10, step * math.floor(min(contrasts) / step))
    end = max(10, step * math.ceil(max(contrasts) / step))
    def point(x):
        return 38 * (x - start) / (end - start)
    result = [f"% Scale in pp: {start}, {end}"]
    for label, *items in rows:
        cells = [label or r"\textcolor{waived}{\emph{Waive}}"]
        for left, right, lo, hi in items:
            require(left <= right and lo <= hi, "Invalid endpoints")
            args = [point(0), point(left), point(right) - point(left), point(lo), point(hi) - point(lo)]
            data = "".join("{" + f"{v:.3f}" + "}" for v in args)
            macro = "nativebar" if label else "waivebar"
            label_range = (signed(lo) if lo == hi else
                           "[" + signed(lo) + "," + signed(hi) + "]")
            cells.append("\\" + macro + data + "{$" + label_range + "$}")
        result.append(" & ".join(cells) + r"\\")
    return "\n".join(result) + "\n"


if __name__ == "__main__":
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("ledger", type=Path)
    command.add_argument("settlement", type=Path)
    args = command.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    print(table(check_settlement(read(args.ledger), read(args.settlement))), end="")
