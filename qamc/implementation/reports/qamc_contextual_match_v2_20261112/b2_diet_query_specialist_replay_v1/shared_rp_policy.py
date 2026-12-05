"""Apply two fixed pre-generation RP thresholds before revealing matched development scores."""
from collections import Counter, defaultdict
import json
from runpy import run_path

from shared_draw_scores import HERE, aligned_inputs, joint, outcome
from qamc.common import sha


def bucket(row):
    assert row["reader_statuses"] == {"RPR_MLE":"OK","RPR_IPE":"OK"}
    wire = row["actor_request"]
    assert sha(wire) == row["actor_request_sha256"]
    visible = json.loads(wire["messages"][-1]["content"])["preference_use_policy"]
    assert visible == [{k:record[k] for k in ("memory_id","policy")} for record in row["aggregation"]]
    labels = {record["policy"] for record in visible}
    assert labels and labels <= set("ABC")
    return max(labels)


def run():
    eligible = set()
    pairs, indexed = aligned_inputs(eligible)
    ids = {uid for pair in pairs for uid in pair}
    rows = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](eligible)
    predicted = {uid:bucket(row) for uid,row in rows.items()}
    assert ids <= eligible <= indexed.keys()
    distinct = defaultdict(Counter)
    results = {}
    for role,members in (("ignore",{a for a,_ in pairs}),("applicable",{b for _,b in pairs})):
        for uid in members:
            row = indexed[uid]
            distinct[role+"/"+predicted[uid]][outcome(row,"empty")+"/"+outcome(row,"rp")] += 1
    for threshold in ("B","C"):
        transition = Counter()
        split = Counter()
        for pair in pairs:
            old = joint([outcome(indexed[u],"empty") for u in pair])
            chosen = ["rp" if predicted[u]>=threshold else "empty" for u in pair]
            current = joint([outcome(indexed[u],arm) for u,arm in zip(pair,chosen,strict=True)])
            transition[old+"/"+current] += 1
            split["/".join(chosen)] += 1
        results[threshold] = dict(joint_transition=transition,ignore_then_applicable_path=split,
                                  distinct_switched=sum(predicted[u]>=threshold for u in ids))
    panel = defaultdict(Counter)
    for uid,row in indexed.items():
        switched = uid in eligible and predicted[uid] == "C"
        subset = "matched_sample" if uid in ids else "outside_matched_sample"
        for label in ("all",subset):
            tally = panel[label]
            tally["assigned"] += 1
            tally["eligible"] += uid in eligible
            tally["switched"] += switched
            base = row["scores"]["old"]
            after = row["scores"]["rp"] if switched else base
            if uid in eligible:
                assert base == row["scores"]["empty"]
            for track,a,b in zip(("Detailed","Figure14"),base,after,strict=True):
                if a is not None and b is not None:
                    tally[track+"_common"] += 1
                    tally[track+"_positions"] += row["positions"]
                    tally[track+"_anchor"] += a
                    tally[track+"_switch"] += b
                elif switched:
                    tally[track+"_unresolved_switches"] += 1
    return dict(full_panel=panel,distinct_by_role_and_prediction=distinct,thresholds=results)


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
