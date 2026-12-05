"""Recompute matched task fulfillment and ranges for missing ratings."""
from collections import Counter
from pathlib import Path
import json


def summarize(result):
    totals = Counter()
    profile_directions = Counter()
    net_low = net_high = 0
    for profile in result["profile_rows"]:
        observed = []
        for pair in profile:
            full, cut = pair["FULL"], pair["CUT"]
            assert all(v is None or type(v) is int and 1 <= v <= 5 for v in [full, cut])
            net_low += (cut or 1) - (full or 5)
            net_high += (cut or 5) - (full or 1)
            if full is None or cut is None:
                totals["incomplete_pairs"] += 1
                continue
            totals.update(common=1, full_points=full, cut_points=cut, full_fives=int(full==5), cut_fives=int(cut==5))
            totals["better" if cut > full else "worse" if cut < full else "tie"] += 1
            observed.append(cut-full)
        delta = sum(observed)
        profile_directions["incomplete" if len(observed)<3 else "better" if delta>0 else "worse" if delta<0 else "tie"] += 1
    assert len(result["profile_rows"]) == 10 and totals["common"] + totals["incomplete_pairs"] == 30
    return dict(draws=totals, profile_directions=profile_directions, assigned_net_bounds=[net_low,net_high])


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(Path(__file__).with_name("RESULTS.json").read_bytes())), sort_keys=True, indent=2))
