"""Count the published attribute prompts needed to compare fixed-answer draws."""
import hashlib
import json
from pathlib import Path
import sys


def coverage(packet, checksum):
    raw = packet.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == checksum
    data = json.loads(raw)
    cells = {}
    for uid, draw, arm, refs in data["assignments"]:
        assert (uid, draw, arm) not in cells
        cells[uid, draw, arm] = refs
    keys = sorted({(uid, draw) for uid, draw, arm in cells})
    assert len(keys) == 93 and len(cells) == len(keys)*3
    out = {}
    for comparator in ("gate","selectivity"):
        for common in (True,False):
            physical, all_prompts = set(), set()
            available = ties = distinct = 0
            for uid,draw in keys:
                arms = {arm:cells[uid,draw,arm] for arm in ("frozen","gate","selectivity")}
                if not (all(arms.values()) if common else arms["frozen"] and arms[comparator]):
                    continue
                available += 1
                pair_tied = True
                for idx in range(5):
                    name = f"attribute_{idx}"
                    a,b = arms["frozen"][name],arms[comparator][name]
                    all_prompts.update((a,b))
                    if a!=b:
                        pair_tied = False
                        distinct += 1
                        physical.update((a,b))
                ties += pair_tied
            out[f"{comparator}/{'three_available' if common else 'pair_available'}"] = dict(
                assigned_draws=len(keys), available_draws=available, identical_five_attribute_inputs=ties,
                unequal_attribute_pairs=distinct, physical_prompts_for_paired_differences=len(physical),
                physical_prompts_for_absolute_scores=len(all_prompts))
    return out


if __name__=="__main__":
    expected=json.loads(Path(__file__).with_name("RESULTS.json").read_bytes())["private_packet_sha256"]
    print(json.dumps(coverage(Path(sys.argv[1]), expected),indent=2,sort_keys=True))
