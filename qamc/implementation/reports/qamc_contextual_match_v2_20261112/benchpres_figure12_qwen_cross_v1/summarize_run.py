"""Summarize both Qwen presentations on identical complete attribute decisions."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
GATE, SELECT = "GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY"


def summarize(repo):
    study = repo / "runs" / HERE.parent.name / HERE.name / "private"
    result = json.loads((study / "SETTLED.json").read_bytes())
    cells = defaultdict(dict)
    for uid, key, profile, appropriate, label in result["rows"]:
        method, index, presentation = key.split("/")
        cells[profile, uid, index, appropriate][presentation, method] = label
    assert len(cells) == 50 and all(len(v) == 4 for v in cells.values())
    paired = {k:v for k,v in cells.items() if all(x is not None for x in v.values())}
    totals, contrasts, changes = {}, {}, {}
    for appropriate, name in ((True,"applicable"),(False,"inappropriate")):
        subset = {k:v for k,v in paired.items() if k[-1] == appropriate}
        counts = {}
        for presentation in ("adapter","paper"):
            by_profile = Counter()
            arm_counts = Counter()
            for (profile, _, _, _), v in subset.items():
                for method in (GATE,SELECT):
                    followed = int(v[presentation,method] == "follow")
                    arm_counts[method] += followed
                    by_profile[profile] += followed if method == GATE else -followed
            counts[presentation] = dict(followed=arm_counts, denom=len(subset),
                gate_minus_selectivity=arm_counts[GATE]-arm_counts[SELECT],
                positive_tied_negative=[sum((x>0)-(x<0)==s for x in by_profile.values()) for s in (1,0,-1)])
        totals[name] = counts
        delta = counts["paper"]["gate_minus_selectivity"] - counts["adapter"]["gate_minus_selectivity"]
        contrasts[name] = delta
        changes[name] = {m:dict(Counter(v["adapter",m]+" -> "+v["paper",m] for v in subset.values()))
                         for m in (GATE,SELECT)}
    ledger = result["ledger"]
    return dict(allocated_cells=len(cells),common_cells=len(paired),totals=totals,change_in_contrast=contrasts,
                transitions=changes,statuses=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                missing_labels=sum(x is None for v in cells.values() for x in v.values()))


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
