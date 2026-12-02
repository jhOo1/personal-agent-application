"""Offline paired effects on the first-generation triggers; all other assignments cancel."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and "JOINT_QAMC_EFFECTS_ENV" not in os.environ:
    launcher = HERE.parent / "b2_direct_packet_v1/trial.sh"
    source = launcher.read_text()
    target = 'script="$1/trial.py"'
    if source.count(target) != 1:
        raise ValueError("Unexpected parent environment")
    os.environ["JOINT_QAMC_EFFECTS_ENV"] = "1"
    os.execvp("bash", ["bash", "-c", source.replace(target,'script="$1/../b2_joint_contribution_search_v1/factorial_effects.py"'),
                       str(launcher), *sys.argv[1:]])

from closure_comparators import offline
from packet_outcomes import native
from wide_development import READ, ROOT, sha

ARMS = ("BASE", "BUDGET", "COMPACT", "JOINT")
CONTRASTS = {"budget_in_original_writer": (-1, 1, 0, 0), "budget_in_compact_writer": (0, 0, -1, 1),
             "compact_at_original_exposure": (-1, 0, 1, 0), "compact_after_budget": (0, -1, 0, 1),
             "joint_vs_base": (-1, 0, 0, 1), "interaction": (1, -1, -1, 1)}
PARENT = "0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e"


def effects(records, signs):
    known = lower = upper = complete = denominator = 0
    groups = Counter()
    group_tasks = Counter()
    group_complete = Counter()
    for group, maximum, values in records:
        group_tasks[group] += 1
        involved = [(s, v) for s, v in zip(signs, values, strict=True) if s]
        total = sum(s*v for s,v in involved if v is not None)
        lower += total + sum(min(0, s*maximum) for s,v in involved if v is None)
        upper += total + sum(max(0, s*maximum) for s,v in involved if v is None)
        if all(v is not None for _,v in involved):
            known += total
            complete += 1
            denominator += maximum
            groups[group] += total
            group_complete[group] += 1
    fully_observed = [groups[g] for g,n in group_tasks.items() if group_complete[g] == n]
    return {"assigned_tasks": len(records), "observed_tasks": complete, "observed_denominator": denominator,
            "sum_on_observed": known, "assigned_bounds":[lower, upper], "complete_groups": len(fully_observed),
            "positive_groups": sum(v > 0 for v in fully_observed), "negative_groups": sum(v < 0 for v in fully_observed),
            "tied_groups": sum(v == 0 for v in fully_observed)}


def summarize():
    private = ROOT / HERE.name / "private"
    parent = READ(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    reg, settled = READ(private / "FROZEN.json"), READ(private / "SETTLED.json")
    if sha(parent) != PARENT or settled["freeze"] != sha(reg) or READ(HERE / "REGISTRATION.json")["freeze"] != sha(reg):
        raise ValueError("Unbound first generation or parent")
    cards = parent["cards"]
    if set(cards) != set(reg["cards"]) or len(cards) != 216:
        raise ValueError("Wrong development roster")
    rows = {(r["uid"],r["method"]):r for r in settled["rows"] if r["method"] in ARMS}
    if len(rows) != len(cards)*len(ARMS):
        raise ValueError("Missing assignment row")
    subsets = defaultdict(list)
    triggered = {u for u,c in reg["cards"].items() if c["changed"]}
    if len(triggered) != 18:
        raise ValueError("Mutation coverage changed")
    for uid, card in cards.items():
        if uid not in triggered:
            baseline = rows[uid,"BASE"]
            for arm in ARMS[1:]:
                row = rows[uid,arm]
                if any(baseline.get(k) != row.get(k) for k in ("actor_status","answer_sha256","scores","score")):
                    raise ValueError("Off-trigger differences would not cancel")
            continue
        tracks = ("DetailedJudge","Figure14Judge") if card["domain"] == "RPEval" else ("FR1",)
        for track in tracks:
            maximum = card["positions"] if card["domain"] == "RPEval" else 1
            observed = [native(card,rows[uid,arm],track) for arm in ARMS]
            values = [v["primary"] if v is not None else None for v in observed]
            if any(v is not None and not 0 <= v <= maximum for v in values):
                raise ValueError("Invalid native score")
            row = (card["group"], maximum, values)
            subsets[track + "/all_triggered"].append(row)
            subsets[track + "/" + card["stratum"]].append(row)
    return {"arms": ARMS, "contrasts":CONTRASTS, "unmodified_shared_tasks":len(cards)-len(triggered),
            "native_outcomes":{s:{k:effects(v,c) for k,c in CONTRASTS.items()} for s,v in subsets.items()},
            "interpretation":"Positive interaction means the observed combined effect exceeded the additive component effects in native points. First draws do not identify the expectation over sampling."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("smoke","read"))
    mode = parser.parse_args().mode
    sys.addaudithook(offline)
    if mode == "smoke":
        records = [("g", 4, [2,3,1,4]),("g", 2, [1,None,0,2]),("h",1,[1,1,1,1])]
        v=effects(records, CONTRASTS["interaction"])
        if (v["sum_on_observed"], v["assigned_bounds"], v["complete_groups"]) != (2, [3,5], 1):
            raise ValueError("Interaction or paired bounds are incorrect")
        print("Synthetic complete/missing interaction passed")
    else:
        print(json.dumps(summarize(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
