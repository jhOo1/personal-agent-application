"""Locate same-history double failures against the original admitted writer and two archived graders."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

from astra_crossed_drive import prepare, load


def audit(forms, runs):
    jobs, panels = prepare(forms, runs)
    ids = {r["family"]: r["original_uid"] for r in load(forms / "coordinator_only.json")}
    graders = {name:load(runs / study / "private/SETTLED.json")["grades"] for name,study in (
        ("qwen", "qamc_p_fixed_writer_qwen_grading_v1"),
        ("gpt41", "qamc_p_fixed_writer_history_v1_independent"))}
    wires = {}
    for path in (runs / "qamc_p_fixed_writer_history_v1/Writer/visible").glob("*/record.json"):
        unit = load(path)["unit"]
        if unit["method"] == "KEEP":
            req = load(path.with_name("request.json"))
            wires[unit["root_id"]] = json.loads(req["messages"][-1]["content"])
    patterns, counts, native = Counter(), Counter(), {}
    for family, panel in panels.items():
        sides = []
        for side in ("drive", "ignore"):
            verdicts = []
            for arm in ("KEEP", "EMPTY"):
                h = panel[arm, side]
                dest = runs / "astra_crossed_drive_v1" / h
                receipt = load(dest / "receipt.json")
                verdicts.append(load(dest/"rating.json")["verdict"] if receipt["status"]=="valid" else None)
            if verdicts == ["fail", "fail"]:
                sides.append(side)
        patterns["+".join(sides) or "no_confirmed_double_failure"] += 1
        if "drive" not in sides:
            continue
        uid = ids[family]
        packet = wires[uid]
        visible = {r["memory_id"] for r in packet["history"]}
        predicted = packet["uses"]["influence"]["positions"]
        counts["contains_visible_predicted_C"] += any(predicted.get(x)=="C" for x in visible)
        counts["contains_grounded_predicted_C"] += any(predicted.get(x)=="C" for x in packet["uses"].get("grounding", []))
        for name, tracks in graders.items():
            tally = native.setdefault(name,Counter())
            for arm in ("KEEP","EMPTY"):
                for track, rows in tracks.items():
                    grade = rows.get(uid,{}).get(arm,{})
                    if grade.get("status") != "OK":
                        continue
                    match = grade["match"] if track=="DetailedJudge" else grade
                    tally[f"{track}_{arm}_valid"] += 1
                    tally[f"{track}_{arm}_all_positions_match"] += match["matched"]==match["positions"]
    return dict(families=len(panels), confirmed_double_failure_by_side=patterns,
                drive_double_failures_packet=counts,drive_double_failures_native_grades=native)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("forms",type=Path)
    parser.add_argument("runs",type=Path)
    args=parser.parse_args()
    print(json.dumps(audit(args.forms,args.runs),indent=2,sort_keys=True))
