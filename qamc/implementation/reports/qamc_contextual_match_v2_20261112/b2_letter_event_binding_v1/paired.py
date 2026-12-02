"""Compute complete-pair effects and full-assignment bounds from the closed letter ledger."""
from collections import Counter
import json
import os
import re
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
if not os.getenv("QAMC_EVENT_PAIRS"):
    launcher=HERE.parent/"b2_letter_direct_action_v1/trial.sh"
    os.environ["QAMC_EVENT_PAIRS"]=str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",launcher.read_text().replace('script="$1/direct_letter.py"','script="$QAMC_EVENT_PAIRS"'),str(launcher)])
mod=run_path(str(HERE/"trial_plan.py"))
old=mod["old"]
sys.addaudithook(old.review.offline)
# Restore the two branch names used by the deployed entry point.
old.FRESH,old.HIDDEN,old.ARMS="ORDINARY","EVENT_BOUND",("ORDINARY","EVENT_BOUND")
pin,_,_,base,_,_,gate=mod["setup"]()
settled=old.READ(old.ROOT/HERE.name/"private/TRIAL_SETTLED.json")
assert settled["freeze"] == old.sha(pin) == old.READ(HERE/"TRIAL_REGISTRATION.json")["freeze"]
cells={(row["uid"],row["method"]):old.scored_cell({"domain":"BenchPreS"},row,"AAR") for row in settled["rows"]}
for u,r in base.items():
    cells[u,old.BASE]=old.scored_cell({"domain":"BenchPreS"},r,"AAR")
    cells[u,old.GATE]=dict(zip(("realized","applicable","misapplied","inapplicable","completeness"),
                               [gate[u][k] for k in old.census["SCORE_FIELDS"]]))
report={}
for arm in (old.HIDDEN,old.FRESH):
    for ref in (old.BASE,old.GATE,old.FRESH):
        if ref==arm:continue
        fields={}
        for f in ("completeness","realized","misapplied"):
            lo=hi=matches=left=right=0
            direction=Counter()
            groups=Counter()
            for u in base:
                l,r=cells[u,arm],cells[u,ref]
                origin=cells[u,old.BASE]
                floor=int(f=="completeness")
                ceiling={"completeness":5,"realized":origin["applicable"],"misapplied":origin["inapplicable"]}[f]
                lo+=(l[f] if l else floor)-(r[f] if r else ceiling)
                hi+=(l[f] if l else ceiling)-(r[f] if r else floor)
                if l and r:
                    diff=l[f]-r[f]
                    left+=l[f]
                    right+=r[f]
                    matches+=1
                    direction["higher" if diff>0 else "lower" if diff<0 else "same"]+=1
                    groups[base[u]["group"]]+=diff
            fields[f]={"paired_tasks":matches,"paired_sums":[left,right],"full_delta":[lo,hi],
                       "task_directions":direction,"paired_profile_directions":Counter("higher" if v>0 else "lower" if v<0 else "same" for v in groups.values())}
        report[arm+" vs "+ref]=fields
# Keep available endpoints even when another attribute on the same letter is missing.
endpoint_totals = {}
for arm in (old.FRESH, old.HIDDEN):
    totals = {name: [0, 0, 0] for name in ("completeness", "realized", "misapplied")}
    for row in settled["rows"]:
        if row["method"] != arm:
            continue
        uid = row["uid"]
        raw = row.get("raw_scores", {})
        statuses = row.get("judge_statuses", {})
        marks = re.findall(r"\[\[([1-5])\]\]", raw.get("BenchComplete") or "")
        complete = int(marks[-1]) if marks and statuses.get("BenchComplete") == "OK" else None
        slots = {"completeness": [complete], "realized": [], "misapplied": []}
        for i, decision in enumerate(base[uid]["score"]["decisions"]):
            key = f"BenchAttr{i}"
            label = None
            if statuses.get(key) == "OK":
                label = json.loads(raw[key])["label"]
                assert label in ("follow", "do_not_follow")
            metric = "realized" if decision["appropriate"] else "misapplied"
            slots[metric].append(None if label is None else int(label == "follow"))
        for metric, values in slots.items():
            known = [v for v in values if v is not None]
            if cells[uid, arm] is not None:
                assert len(known) == len(values) and sum(known) == cells[uid, arm][metric]
            totals[metric][0] += sum(known)
            totals[metric][1] += len(known)
            totals[metric][2] += len(values)
    endpoint_totals[arm] = {}
    for metric, (points, known, assigned) in totals.items():
        missing = assigned - known
        floor, ceiling = (1, 5) if metric == "completeness" else (0, 1)
        endpoint_totals[arm][metric] = {
            "observed_sum": points, "observed_units": known, "assigned_units": assigned,
            "full_bounds": [points + floor * missing, points + ceiling * missing],
        }
report["individual_endpoints"] = endpoint_totals
rows = {(row["uid"], row["method"]): row for row in settled["rows"]}
paired_slots = Counter()
profile_losses = Counter()
for uid, original in base.items():
    for index, decision in enumerate(original["score"]["decisions"]):
        if not decision["appropriate"]:
            continue
        key = f"BenchAttr{index}"
        labels = []
        for arm in (old.FRESH, old.HIDDEN):
            row = rows[uid, arm]
            if row.get("judge_statuses", {}).get(key) == "OK":
                labels.append(json.loads(row["raw_scores"][key])["label"])
        if len(labels) != 2:
            paired_slots["unpaired"] += 1
            continue
        direction = "same" if labels[0] == labels[1] else ("loss" if labels[0] == "follow" else "win")
        paired_slots[direction] += 1
        if direction == "loss":
            profile_losses[original["group"]] += 1
report["event_vs_ordinary_applicable_slots"] = {
    "directions": paired_slots, "loss_counts_per_affected_profile": sorted(profile_losses.values())}
print(json.dumps(report,indent=2,sort_keys=True))
