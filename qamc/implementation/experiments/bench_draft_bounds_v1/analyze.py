"""Standard-library analysis of the anonymous BenchPreS draft ledger."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
RULES = "a1c051c76e3f9be3f218b4cb60dbe2fcd7c5c948547c8db0c27f5cc281395176"
METHODS = ("QAMC", "Des2Gen", "Selectivity")
GROUPS = {"compiled": "C", "delegated": "G", "all": ""}
PROFILES = ["C-"] + ["C+"] * 3 + ["G-"] * 3 + ["G+"] * 3
NQ, SEED, B = 39, 47024, 10_000
INTERIM, FINAL = "interim-round-1", "all-three-rounds"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_rules():
    raw = (HERE / "PROTOCOL.md").read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == RULES, "Analysis rules have changed")


def validate(data):
    check_rules()
    require(set(data) == {"rules", "scope", "profiles", "rounds"}, "Invalid ledger")
    require(data["profiles"] == PROFILES and data["rules"] == RULES, "Wrong design")
    n = len(data["rounds"])
    require((n, data["scope"]) in ((1, INTERIM), (3, FINAL)), "Partial or mislabeled rounds")
    for grid in data["rounds"]:
        require(len(grid) == NQ, "A round must include 39 request blocks")
        for row in grid:
            cells = row.split()
            require(len(cells) == 11, "Expected ten profiles and four checks")
            require(len(cells[-1]) == 4 and set(cells[-1]) <= set("vd?"), "Bad control")
            for j, cell in enumerate(cells[:-1]):
                require(len(cell) == 3 and set(cell) <= set("fwpFWPx?"), "Bad outcome")
                if PROFILES[j].endswith("-"):
                    require("w" not in cell.lower(), "Bold waiver on non-bold profile")
                if j < 4 and (set(cell[::2]) & {"?", "x"}):
                    require(cells[-1][j] == "?", "Unverified writer comparison")


def passes(code, waive):
    return int(code.lower() == "p" or (waive and code.lower() == "w"))


def interval(code, waive):
    if code in ("f", "w", "p"):
        value = passes(code, waive)
        return value, value
    require(code in ("F", "W", "P", "x", "?"), "Unknown grade")
    return 0, 1


def totals(codes, waive):
    counts = Counter(codes)
    unchanged = sum(counts[k] for k in "fwp")
    changed = sum(counts[k] for k in "FWP")
    low = sum(counts[k] * passes(k, waive) for k in "fwp")
    return dict(unchanged=unchanged, changed=changed, ungraded=counts["x"],
                unverified=counts["?"], draft=[low, low + len(codes) - unchanged])


@lru_cache(maxsize=1)
def resamples():
    rng = random.Random(SEED)
    return tuple(tuple(rng.randrange(NQ) for _ in range(NQ)) for _ in range(B))


def percentile_envelope(lower, upper, denominator):
    require(len(lower) == len(upper) == NQ, "One paired block per request required")
    require(all(a <= b for a, b in zip(lower, upper)), "Reversed endpoints")
    idx = (B - 1) * 25 // 1000
    def quantile(values, rank):
        samples = sorted(sum(map(values.__getitem__, draw)) for draw in resamples())
        return round(100 * samples[rank] / denominator, 4)
    return [quantile(lower, idx), quantile(upper, B - 1 - idx)]


def paired(blocks, columns, opponent, waive):
    """Keep each request's profiles and rounds together in every resample."""
    lower, upper = [], []
    profile_lo = Counter()
    profile_hi = Counter()
    n = 0
    for request in blocks:
        lo = hi = 0
        for row in request:
            for p in columns:
                a, b = interval(row[p][0], waive)
                c, d = interval(row[p][opponent], waive)
                lo += a - d
                hi += b - c
                profile_lo[p] += a - d
                profile_hi[p] += b - c
                n += 1
        lower.append(lo)
        upper.append(hi)
    low, high = sum(lower), sum(upper)
    require(n == NQ * len(blocks[0]) * len(columns), "Unbalanced profile blocks")
    leave_one_out = None
    if len(columns) > 1:
        denom = n - n // len(columns)
        leave_one_out = [round(100 * (low - max(profile_lo.values())) / denom, 4),
                         round(100 * (high - min(profile_hi.values())) / denom, 4)]
    return dict(passes=[low, high], pp=[round(100 * v / n, 4) for v in (low, high)],
                cluster95_pp=percentile_envelope(lower, upper, n),
                omit_profile_range_pp=leave_one_out)


def section(blocks, columns, waive):
    n = len(columns) * NQ * len(blocks[0])
    arms = {}
    for i, name in enumerate(METHODS):
        codes = [row[p][i] for request in blocks for row in request for p in columns]
        require(len(codes) == n, "Grid changed")
        arms[name] = totals(codes, waive)
    contrasts = {}
    for i, name in enumerate(METHODS[1:], 1):
        contrast = paired(blocks, columns, i, waive)
        a, b = arms[METHODS[0]]["draft"]
        c, d = arms[name]["draft"]
        require(contrast["passes"] == [a - d, b - c], "Inconsistent paired bounds")
        contrasts[name] = contrast
    return dict(assigned=n, methods=arms, QAMC_minus=contrasts)


def summarize(data):
    validate(data)
    report = dict(scope=data["scope"], requests=NQ, seed=SEED, replicates=B, panels={})
    panels = [(f"round-{i}", [grid]) for i, grid in enumerate(data["rounds"], 1)]
    if data["scope"] == FINAL:
        panels.insert(0, ("all-rounds", data["rounds"]))
    for name, grids in panels:
        blocks = [[grid[q].split() for grid in grids] for q in range(NQ)]
        checks = Counter(code for req in blocks for row in req for code in row[-1])
        results = dict(writer_check=dict(deletion_only=checks["v"], different=checks["d"],
                                         unverified=checks["?"]))
        for metric in ("Joint", "waive-bold", "no-bold-profile", "bold-profile"):
            groups = {}
            for group, prefix in GROUPS.items():
                cols = [i for i, tag in enumerate(PROFILES)
                        if tag.startswith(prefix)
                        and (metric != "no-bold-profile" or tag.endswith("-"))
                        and (metric != "bold-profile" or tag.endswith("+"))]
                groups[group] = section(blocks, cols, metric == "waive-bold")
            results[metric] = groups
        report["panels"][name] = results
    return report


def show(report):
    print(report["scope"], "| 39 paired request clusters | 10,000 resamples | seed 47024")
    print("Q/D/S = QAMC, Des2Gen, Selectivity. Counts = draft Joint pass bounds.")
    print("Each audit triple gives changed / ungraded / unverified. Other columns are percentage points.")
    for name, panel in report["panels"].items():
        print("\n", name, "  Compiled Q vs S writer checks", panel["writer_check"])
        for metric, groups in panel.items():
            if metric == "writer_check":
                continue
            print(metric)
            for group, row in groups.items():
                arms = list(row["methods"].values())
                print(" ", group, "N", row["assigned"], "Q/D/S", *(a["draft"] for a in arms),
                      " audit", *(f"{a['changed']}/{a['ungraded']}/{a['unverified']}" for a in arms))
                for opponent, v in row["QAMC_minus"].items():
                    print("    Q minus", opponent, v["pp"], "cluster 95%", v["cluster95_pp"],
                          "leave one profile", v["omit_profile_range_pp"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = summarize(json.loads(args.ledger.read_text(encoding="utf-8-sig")))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        show(result)


if __name__ == "__main__":
    main()
