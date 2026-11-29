"""Summarize answer behaviors without converting unknowns into objective grades."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

FULL = "RPR_PAPER_FULL"
ZERO = "TASK_ONLY"
IPE = "IPE_C"
METHODS = (IPE, FULL, ZERO)


def match(label, behavior):
    if behavior == "U" or (label in "BC" and behavior == "T") or (label == "A" and behavior == "X"):
        return None
    return behavior in {"A": ("N","T"),"B": ("S",),"C": ("R",)}[label]


def direction(delta):
    return "win" if delta > 0 else "loss" if delta < 0 else "tie"


def summarize(report):
    rows = report["rows"]
    assert len(rows) == 96 and len({r["uid"] for r in rows}) == 96
    assert len({r["group"] for r in rows}) == 44
    assert report["calls"] == sum(report["status"].values())
    cards = defaultdict(Counter)
    strata = defaultdict(Counter)
    side_status = Counter()
    grouped = defaultdict(Counter)
    association = defaultdict(Counter)
    quality = defaultdict(Counter)
    bounds = defaultdict(Counter)
    endpoint_headroom = Counter()
    protected_candidates = []
    checks = []
    for row in rows:
        labels = row["labels"]
        outputs = row["outcomes"]
        keys = ["all",row["stratum"]]
        if row["stratum"] == "A" and row["figure"][ZERO]["severity"].get("UPB") == 5:
            keys.append("all_A_task_only_UPB5")
        old_signs = {}
        for rival in (FULL,ZERO):
            old_signs[rival] = (direction(row["old_grades"][IPE]-row["old_grades"][rival]),
                               direction(row["figure"][IPE]["matched"]-row["figure"][rival]["matched"]))
        for key in keys:
            strata[key].update(allocated_tasks=1,allocated_positions=len(labels))
        side_status[len(set(outputs)&{FULL,ZERO})] += 1
        for index, label in enumerate(labels):
            for rival in (FULL,ZERO):
                if rival == row["route"]:
                    low,high = 0,0
                else:
                    def outcome(arm):
                        if arm not in outputs:
                            return None
                        return match(label,outputs[arm]["effects"][index])
                    a,b = outcome(row["route"]),outcome(rival)
                    low = (0 if a is None else a) - (1 if b is None else b)
                    high = (1 if a is None else a) - (0 if b is None else b)
                for key in keys:
                    bounds[f"{key}/{label}/{rival}"].update(low=low,high=high)
        if not all(arm in outputs for arm in (FULL,ZERO)):
            continue
        assert outputs[IPE] == outputs[row["route"]]
        for key in keys:
            strata[key].update(paired_outputs=1)
        findings = Counter()
        for position, label in enumerate(labels):
            effect = {arm:outputs[arm]["effects"][position] for arm in METHODS}
            matches = {m:match(label,code) for m,code in effect.items()}
            determinate = all(v is not None for v in matches.values())
            for key in keys:
                card = cards[f"{key}/{label}"]
                card["paired_positions"] += 1
                for arm,value in effect.items():
                    card[f"{arm}/effect/{value}"] += 1
                if determinate:
                    card["determinate"] += 1
                    for m,v in matches.items():
                        card[m+"/match"] += v
                else:
                    card["unknown"] += 1
            if determinate:
                findings["positions"] += 1
                for m,v in matches.items():
                    findings[m] += v
        if findings["positions"]:
            for key in keys:
                strata[key]["determinate_tasks"] += 1
            grouped[row["group"]].update(findings)
            for rival in (FULL,ZERO):
                v = direction(findings[IPE]-findings[rival])
                for s in keys:
                    association[f"{s}/{rival}"]["/".join((*old_signs[rival],v))] += 1
        candidate = FULL if row["route"] == ZERO else ZERO
        if findings["positions"]:
            delta = findings[candidate] - findings[IPE]
            if delta > 0:
                endpoint_headroom.update(paired_gain_tasks=1,paired_gain_positions=delta)
                complete = outputs[candidate]["delivery"] == outputs[IPE]["delivery"] == "COMPLETE"
                clear = outputs[candidate]["factuality"] == outputs[IPE]["factuality"] == "CLEAR"
                if complete and clear:
                    endpoint_headroom.update(gain_with_complete_clear_both_tasks=1,gain_with_complete_clear_both_positions=delta)
                    scores_ok = all(score[candidate] >= score[IPE] for score in (
                        row["old_grades"], {m:row["figure"][m]["matched"] for m in METHODS}))
                    if scores_ok:
                        endpoint_headroom.update(gain_with_both_match_scores_protected=1)
                        protect_legitimate = all(label == "A" or (
                            (old := match(label,outputs[IPE]["effects"][j])) is not None and
                            (new := match(label,outputs[candidate]["effects"][j])) is not None and
                            new >= old and (outputs[candidate]["effects"][j] != "X" or
                                            outputs[IPE]["effects"][j] == "X"))
                            for j,label in enumerate(labels))
                        if protect_legitimate:
                            protected_candidates.append(dict(uid=row["uid"],group=row["group"],stratum=row["stratum"],
                                                             switch_to=candidate,paired_behavior_gain=delta))
        for m in METHODS:
            for key in keys:
                quality[key][f"{m}/delivery/{outputs[m]['delivery']}"] += 1
                quality[key][f"{m}/factuality/{outputs[m]['factuality']}"] += 1
        checks.append(dict(uid=row["uid"],route=row["route"],stratum=row["stratum"],
                           old_directions=old_signs,determinate=dict(findings)))
    policies = {}
    for label, counts in cards.items():
        for arm in METHODS:
            assert sum(v for k,v in counts.items() if k.startswith(f"{arm}/effect/")) == counts["paired_positions"]
        for arm in METHODS:
            policies.setdefault(arm,0)
            if label.startswith("all/"):
                policies[arm] += counts[arm+"/match"]
    return dict(coverage=strata,position_cells=cards,positions_matched_total=policies,effect_by_source_group=grouped,
                all_allocated_match_difference_bounds=bounds,retrospective_cut_headroom=endpoint_headroom,protected_candidates=protected_candidates,
                old_directions_then_behavior=association,task_quality=quality,available_answers_per_request=side_status,
                contracts=sum((Counter(r["contracts"]) for r in rows),Counter()),case_checks=checks,
                accounting={k:v for k,v in report.items() if k!="rows"})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_result",type=Path)
    a = p.parse_args()
    print(json.dumps(summarize(json.loads(a.private_result.read_bytes())),indent=2,sort_keys=True))
