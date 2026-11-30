"""Keep negative results and missing-score bounds visible on the frozen assignment."""

from collections import Counter, defaultdict
import json

from capability_trial import ARMS, PRIVATE, metrics
from summarize_reassembly import aligned

REFERENCES = (*ARMS[1:], "SPECIALIST")


def comparison(entries, reference):
    details = Counter()
    total_adaptive, total_reference = Counter(), Counter()
    interval_low = interval_high = 0
    for values, flags in entries:
        adaptive, other = values["ADAPTIVE"], values[reference]
        allocation = values["SPECIALIST"]["positions"]
        interval_low += (adaptive["primary"] if adaptive else 0) - (other["primary"] if other else allocation)
        interval_high += (adaptive["primary"] if adaptive else allocation) - (other["primary"] if other else 0)
        if not aligned(values, ("ADAPTIVE", reference)):
            continue
        details["pairs"] += 1
        total_adaptive.update(adaptive)
        total_reference.update(other)
        if flags["ADAPTIVE"] == [] and flags[reference] == []:
            details["unflagged_pairs"] += 1
            details["unflagged_positions"] += adaptive["positions"]
            details["unflagged_adaptive"] += adaptive["primary"]
            details["unflagged_reference"] += other["primary"]
    return {"assigned_delta_bounds": [interval_low, interval_high], "coverage": dict(details),
            "adaptive": dict(total_adaptive), "reference": dict(total_reference)}


def diagnose(plan, result):
    rows = {(r["uid"], r["method"]): r for r in result["rows"]}
    panels = defaultdict(list)
    observed = defaultdict(Counter)
    for card in plan["rows"]:
        uid, domain = card["uid"], card["domain"]
        arms = {arm: rows[uid, arm] for arm in ARMS}
        values = {arm: metrics(card, item["score"]) for arm, item in arms.items()}
        values["SPECIALIST"] = metrics(card, card["base_score"])
        flags = {arm: item.get("score_flags") for arm, item in arms.items()}
        flags["SPECIALIST"] = card["base_flags"]
        adaptive, static = arms["ADAPTIVE"], arms["STATIC"]
        packet_changed = adaptive["actor_request_sha256"] != static["actor_request_sha256"]
        exposure_changed = adaptive["visible_ids"] != static["visible_ids"]
        event = ("source_list_changed" if exposure_changed else "assignment_only") if packet_changed else "same_wire"
        for key in (domain, domain + "/" + card["stratum"], domain + "/" + event):
            panels[key].append((values, flags))
            audit = observed[key]
            audit["assigned"] += 1
            audit["same_wire"] += not packet_changed
            audit["assignment_only"] += packet_changed and not exposure_changed
            audit["source_list_changed"] += exposure_changed
            audit["unavailable_answer_either"] += not (adaptive["answer_sha256"] and static["answer_sha256"])
            audit["both_answers_differ"] += bool(
                adaptive["answer_sha256"] and static["answer_sha256"]
                and adaptive["answer_sha256"] != static["answer_sha256"])
        if not packet_changed and adaptive["answer_sha256"] != static["answer_sha256"]:
            raise ValueError("one physical Actor wire produced different answers for two arms")
    return {
        "groups": {key: {"observed": dict(observed[key]), "comparisons": {
            ref: comparison(entries, ref) for ref in REFERENCES
        }} for key, entries in panels.items()},
        "model_requests": 0,
    }


if __name__ == "__main__":
    plan, result = (json.loads((PRIVATE / file).read_bytes()) for file in ("FROZEN.json", "RESULTS.json"))
    print(json.dumps(diagnose(plan, result), indent=2, sort_keys=True))
