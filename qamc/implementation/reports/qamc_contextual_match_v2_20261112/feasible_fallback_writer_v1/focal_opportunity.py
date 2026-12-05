"""Count archived alternatives that improve focal consistency without losing whole-task Match."""
from collections import Counter
from pathlib import Path
import json
import sys

from focal_score_agreement import paired_rows


def summarize(root):
    changes = Counter()
    score_shapes = Counter()
    groups = {}
    unknown = {"missing", "uncertain"}
    frozen = json.loads((root/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json").read_bytes())["grades"]
    cards = json.loads((root/"b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    public = Path(__file__).resolve().parent.parent
    portable = json.loads((public/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
    paired = json.loads((public/"b2_same_task_delivery_v1/PAIRED_ROWS.json").read_bytes())
    keyed = {(r["task"],r["task_history"],r["stratum"]):r for r in portable}
    anchor = {}
    roster = json.loads((root/"b2_packet_writer_cross_v1_deployment/private/SETTLED.json").read_bytes())["scores"]
    for uid,row in zip(sorted(roster),paired,strict=True):
        key = (row["family"],row["input_group"],row["stratum"])
        r = keyed[key]
        assert r["scores"]["rp"] == row["scores"]["RPR_PAPER_FULL"]
        assert r["positions"] == len(cards[uid]["sources"]) and r["stratum"] == cards[uid]["stratum"]
        anchor[uid] = r["scores"]
    double_miss = {}
    recovery = []
    for uid, arms in paired_rows(root).items():
        general, feasible = arms["GENERAL"], arms["FEASIBLE"]
        ka, kb = general[0], feasible[0]
        if ka in unknown or kb in unknown:
            change = "unresolved"
        elif "inapplicable" in (ka, kb):
            change = "applicability_disputed_or_inapplicable"
        elif ka == kb == "consistent":
            change = "both_consistent"
        elif kb == "consistent":
            change = "feasible_only_consistent"
        elif ka == "consistent":
            change = "general_only_consistent"
        else:
            change = "neither_consistent"
        changes[change] += 1
        delta = tuple(b-a for a,b in zip(general[1], feasible[1], strict=True))
        score_shapes[(change,delta)] += 1
        if change in ("feasible_only_consistent","general_only_consistent"):
            winner = feasible if change == "feasible_only_consistent" else general
            against_anchor = []
            for index, track in enumerate(("DetailedJudge","Figure14Judge")):
                g = frozen[track].get(uid,{}).get("KEEP",{})
                if g.get("status") != "OK":
                    against_anchor.append(None)
                    continue
                anchor_match = (g["match"] if index == 0 else g)["matched"]
                against_anchor.append(winner[1][index]-anchor_match)
            for i,val in enumerate(against_anchor):
                assert val is None or val == winner[1][i]-anchor[uid]["KEEP"][i]
            def difference(arm):
                return [v-a if a is not None else None for v,a in zip(winner[1],anchor[uid][arm],strict=True)]
            recovery.append(dict(action=change,relative_to_fixed_keep=against_anchor,
                                 relative_to_deployment=difference("old"),relative_to_rp=difference("rp")))
        if change == "neither_consistent":
            double_miss[uid] = {"deployed":anchor[uid]["old"], "rp":anchor[uid]["rp"],
                                "general":general[1],"feasible":feasible[1]}
        groups[uid] = change
    assert len(groups) == len({cards[k]["group"] for k in groups}) == 25
    return {"resolved_double_miss":list(double_miss[u] for u in sorted(double_miss)), "assigned_source_groups":len(groups),"action_pairs":dict(sorted(changes.items())),
            "alternative_vs_frozen":sorted(recovery,key=lambda row: str(row)),
            "whole_task_match_change":[dict(action=k,detailed=d[0],figure14=d[1],groups=n)
                                       for (k,d),n in sorted(score_shapes.items())]}


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
