"""Compare the saved ordinary selector with uniform sampling of the same three draws."""
from collections import Counter
import json
from pathlib import Path

from recipient_select import FORMAT, MODEL, PROMPTS, inventory, measures, run, sha, valid


def passed(row):
    return int(row["old_completeness"] == 5 and all(bool(a["follow"]) == bool(a["appropriate"]) for a in row["attributes"]))


def summarize():
    rows, _ = inventory()
    draw_passes = Counter()
    profile_net_thirds = Counter()
    groups = Counter()
    conditional = Counter()
    total = Counter()
    zero_pool = Counter()
    errors = Counter()
    for uid in sorted({r["uid"] for r in rows}):
        matched = [r for r in rows if r["uid"] == uid]
        if not all(r["old_strict_score"] for r in matched):
            continue
        gate = sorted((r for r in matched if r["method"] == run.GATE), key=lambda r:(sha(r["answer"]), r["draw"]))
        assert len(gate) == 3 and len(matched) == 6
        path = run.RUN.with_name("recipient_letter_selection_v1") / sha([uid,"ordinary"])
        receipt = run.read(path/"receipt.json")
        req = run.read(path/"request.json")
        payload = json.loads(req["messages"][1]["content"])
        rating = run.read(path/"rating.json")
        assert receipt["status"] == "valid" and receipt["returned_model"] == req["model"] == MODEL
        assert req["messages"][0]["content"] == PROMPTS["ordinary"] + FORMAT
        assert payload["letters"] == [r["answer"] for r in gate] and valid(rating, payload)
        selected = gate[rating["choice"]-1]
        hits = sum(passed(r) for r in gate)
        if not hits:
            slots = list(zip(*(r["attributes"] for r in gate), strict=True))
            assert all(len({(a["appropriate"], a["attribute"]) for a in slot}) == 1 for slot in slots)
            fixed_omission = any(slot[0]["appropriate"] and all(not a["follow"] for a in slot) for slot in slots)
            fixed_misuse = any(not slot[0]["appropriate"] and all(a["follow"] for a in slot) for slot in slots)
            incomplete = all(r["old_completeness"] < 5 for r in gate)
            zero_pool[f"persistent_omission={int(fixed_omission)},misuse={int(fixed_misuse)},incomplete={int(incomplete)}"] += 1
        hit = passed(selected)
        conditional[f"{hits}_available"] += 1
        conditional[f"{hits}_available_selected_pass"] += hit
        profile = selected["profile_group"]
        groups[profile] += 1
        profile_net_thirds[profile] += 3*hit-hits
        total.update(tasks=1, selected_pass=hit, oracle_pass=int(hits>0), random_pass_thirds=hits,
                     selected_misuse=measures(selected)["MR"], random_misuse_thirds=sum(measures(r)["MR"] for r in gate))
        for a in selected["attributes"]:
            if not a["appropriate"] and a["follow"]:
                errors[a["attribute"]] += 1
        for r in gate:
            draw_passes[r["draw"]] += passed(r)
    assert total["tasks"] == 32 and total["selected_pass"] == 23
    omit = [total["selected_pass"]*3-total["random_pass_thirds"]-d for d in profile_net_thirds.values()]
    return dict(counts=total,by_draw=draw_passes,quality_mix=conditional,zero_pool_patterns=zero_pool,profiles=len(groups),
                positive_profiles=sum(d>0 for d in profile_net_thirds.values()),
                negative_profiles=sum(d<0 for d in profile_net_thirds.values()),
                tied_profiles=sum(d==0 for d in profile_net_thirds.values()),
                leave_one_profile_out_net_thirds=[min(omit),max(omit)]),errors


if __name__ == "__main__":
    result, _ = summarize()
    print(json.dumps(result,indent=2,sort_keys=True))
