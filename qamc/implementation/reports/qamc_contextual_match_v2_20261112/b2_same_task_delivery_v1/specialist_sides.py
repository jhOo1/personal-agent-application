"""Cross archived answers to locate the internal specialist's paired advantage."""
from collections import defaultdict
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("CONSENSUS_EMPTY_NATIVE", "DIET_COUNT")


def analyze(rows, arms):
    groups = defaultdict(list)
    for row in rows:
        if all(None not in row["scores"][arm] for arm in arms):
            groups[row["family"]].append(row)
    result = {}
    for stratum in ("B_only", "contains_C"):
        cells = defaultdict(list)
        for group in groups.values():
            ignore = [row for row in group if row["stratum"] == "all_A"]
            applicable = [row for row in group if row["stratum"] == stratum]
            pairs = list(product(ignore, applicable))
            if not pairs:
                continue
            for left, right in product(arms, repeat=2):
                passed = sum(all(r["scores"][a] == [r["positions"]] * 2
                                 for r, a in ((i, left), (p, right))) for i, p in pairs)
                cells[left, right].append((passed, len(pairs)))
        result[stratum] = {
            f"{left}/{right}": {"passed": sum(n for n, _ in counts),
                                "pairs": sum(k for _, k in counts), "task_families": len(counts),
                                "equal_family_pass_percent": round(100 * sum(n / k for n, k in counts) / len(counts), 2)}
            for (left, right), counts in cells.items()}
    return result


if __name__ == "__main__":
    rows = json.loads((HERE / "PAIRED_ROWS.json").read_bytes())
    controls = json.loads((HERE / "SPECIALIST_CONTROLS.json").read_bytes())
    for row in rows:
        row["scores"]["SPECIALIST_BASE"] = row["scores"]["DIET_COUNT"]
    for control in controls:
        row = rows[control["row_index"]]
        assert control["COUNT"] == row["scores"]["DIET_COUNT"]
        row["scores"]["SPECIALIST_BASE"] = control["BASE"]
    rows = [row for row in rows if all(None not in row["scores"][m] for m in (*ARMS, "SPECIALIST_BASE"))]
    output = {"complete_methods": analyze(rows, ARMS),
              "same_specialist_writer": analyze(rows, ("SPECIALIST_BASE", "DIET_COUNT"))}
    print(json.dumps(output, indent=2))
