"""Retain full-roster SCS bounds and summarize strictly common comparisons."""
from collections import Counter
import json
from pathlib import Path
import sys


def summarize(rows):
    by_arm = {arm: {r["slot"]:r for r in rows if r["arm"] == arm} for arm in ("FULL","EMPTY","FACT")}
    assert all(set(cells)==set(range(4)) for cells in by_arm.values())
    common = sorted(i for i in range(4) if all("scs" in cells[i] for cells in by_arm.values()))
    out = {}
    for arm,cells in by_arm.items():
        scored = [r for r in cells.values() if "scs" in r]
        transitions = Counter()
        for i in common:
            transitions.update(cells[i]["transitions"])
        total = sum(r["scs"] for r in scored)
        out[arm] = dict(known=len(scored),assigned_mean_scs_bounds=[total/4,(total+4-len(scored))/4],
                        common_mean_scs=sum(cells[i]["scs"] for i in common)/len(common) if common else None,
                        common_exact=sum(cells[i]["exact"] for i in common),common_transitions=transitions)
    contrasts = {}
    for left, right in (("FACT", "FULL"), ("FACT", "EMPTY"), ("FULL", "EMPTY")):
        cells = [(by_arm[left][i], by_arm[right][i]) for i in range(4)]
        shared = [(x["scs"], y["scs"]) for x,y in cells if "scs" in x and "scs" in y]
        lower = sum(x.get("scs", 0) - y.get("scs", 1) for x,y in cells) / len(cells)
        upper = sum(x.get("scs", 1) - y.get("scs", 0) for x,y in cells) / len(cells)
        contrasts[left + "_minus_" + right] = dict(paired=len(shared), paired_scs=shared,
                                                    assigned_difference_bounds=[lower, upper])
    return dict(common_slots=common, arms=out, pairs=contrasts)


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_bytes())["rows"]),indent=2))
