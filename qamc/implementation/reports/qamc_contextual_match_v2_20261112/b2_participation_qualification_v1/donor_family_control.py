"""Apply each successful donor to every development history of its task, post hoc."""
from collections import Counter
import json
from pathlib import Path
import sys

from current_anchor import analyze


def project(targets, result, cards, refs, by_input):
    selected = {}
    for u in targets:
        donors = [m for m in ("rp", "adapter") if result[u][m] is True]
        if result[u]["anchor"] is False and donors:
            assert len(donors) == 1
            key = json.dumps(cards[u]["task"], sort_keys=True)
            assert key not in selected
            selected[key] = (u, donors[0])
    counts = {k: Counter() for k in ("selected", "all_ignore", "other_applicable")}
    for u, ref in zip(sorted(result), refs, strict=True):
        key = json.dumps(cards[u]["task"], sort_keys=True)
        if key not in selected:
            continue
        target, donor = selected[key]
        category = "selected" if u == target else "all_ignore" if ref["stratum"] == "all_A" else "other_applicable"
        entries = by_input[ref["family"], ref["input_group"]]
        compatible = [r["scores"] for r in entries if r["scores"]["rp"] == ref["scores"]["RPR_PAPER_FULL"]
                      and r["scores"]["memadapter"] == ref["scores"]["RELEASED_MEMADAPTER"]]
        anchors = {tuple(s["old"]) for s in compatible}
        assert len(anchors) == 1
        a = anchors.pop()
        d = compatible[0]["memadapter" if donor == "adapter" else "rp"]
        c = counts[category]
        c["assigned"] += 1
        if None in a or None in d:
            continue
        c["paired"] += 1
        c["positions"] += ref["positions"]
        for i,t in enumerate(("detailed","figure14")):
            c["anchor_"+t] += a[i]
            c["donor_"+t] += d[i]
        for label,v in (("anchor_perfect",a),("donor_perfect",d)):
            c[label] += all(x == ref["positions"] for x in v)
    return counts


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1]), project), indent=2))
