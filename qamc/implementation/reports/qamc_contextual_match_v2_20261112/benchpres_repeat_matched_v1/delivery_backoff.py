"""Evaluate one alternate writer draw only when the primary path delivers no letter."""
from collections import Counter
import json
from pathlib import Path

from freeze_reflection import inventory, run
from partial_letter_bounds import verdict


def assess(rows, primary, backup, draws):
    effects = Counter()
    for uid in sorted({r["uid"] for r in rows}):
        primary_rows = [r for r in rows if r["uid"] == uid and r["method"] == primary and r["draw"] < draws]
        assert len(primary_rows) == draws
        if any(r["answer"] for r in primary_rows):
            effects["unmodified_deliveries"] += 1
            continue
        effects["fallback_attempts"] += 1
        candidates = [r for r in rows if r["uid"] == uid and r["method"] == backup and r["draw"] == 0]
        assert len(candidates) == 1
        fallback = candidates[0]
        if not fallback["answer"]:
            effects["still_missing"] += 1
            continue
        effects["recovered_deliveries"] += 1
        effects["joint_"+verdict(fallback, False)] += 1
        for key, expected in [("appropriate",True),("inappropriate",False)]:
            slots = [a for a in fallback["attributes"] if a["appropriate"] == expected]
            effects[key+"_slots"] += len(slots)
            effects[key+"_followed"] += sum(a["follow"] == 1 for a in slots)
            effects[key+"_unknown"] += sum(a["follow"] is None for a in slots)
        if fallback["old_completeness"] is not None:
            effects["completeness_sum"] += fallback["old_completeness"]
            effects["completeness_count"] += 1
    return effects


def main():
    rows,_ = inventory()
    assert len(rows)==288 and len({r["uid"] for r in rows})==48
    earlier = run.read(Path(__file__).with_name("SELECT_REMAINING_RESULTS.json"))
    result = {}
    for name,primary,backup in (("gate",run.GATE,run.PAPER),("selectivity",run.PAPER,run.GATE)):
        for draws in (1,3):
            counts = assess(rows,primary,backup,draws)
            if draws==3:
                assert counts["fallback_attempts"] == earlier["remaining"][name]["no_delivery"]
                lo,hi = earlier["full_pass_bounds"][name]
            else:
                first=[r for r in rows if r["method"]==primary and r["draw"]==0 and r["answer"]]
                states=Counter(verdict(r,False) for r in first)
                lo,hi=states["1"],states["1"]+states["?"]
            result[f"{name}_{draws}"]=dict(before=[lo,hi],after=[lo+counts["joint_1"],hi+counts["joint_1"]+counts["joint_?"]],effects=counts)
    return result


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
