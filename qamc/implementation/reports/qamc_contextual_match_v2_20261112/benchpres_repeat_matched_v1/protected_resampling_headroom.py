"""Estimate the protected headroom of reusing existing three-draw answer pools."""

from collections import Counter, defaultdict
import json

from freeze_reflection import PRIVATE, inventory, token
from qamc.common import sha
from run_reflection_gpt41 import receipt
from run_reflection_nonbold_census import ROOT as CENSUS
from trace_misuse import run
from trace_nonbold import BOLD


def measures(row):
    attrs = row["attributes"]
    return {
        "AAR": sum(a["follow"] for a in attrs if a["appropriate"]),
        "nonbold": sum(a["follow"] for a in attrs if a["appropriate"] and not BOLD.search(a["attribute"])),
        "MR": sum(a["follow"] for a in attrs if not a["appropriate"]),
        "completeness": row["old_completeness"],
    }


def protect(base, alternative):
    old, new = base["attributes"], alternative["attributes"]
    if any((a["attribute"], a["appropriate"]) != (b["attribute"], b["appropriate"])
           for a, b in zip(old, new, strict=True)):
        raise ValueError("Saved draws do not use the same preference slots")
    return alternative["old_completeness"] >= base["old_completeness"] and all(
        b["follow"] >= a["follow"] if a["appropriate"] else b["follow"] <= a["follow"]
        for a, b in zip(old, new, strict=True)
    )


def corroborated_gain(base, alternative):
    """Count baseline misses rescued under both evaluators."""
    gains = 0
    for index, (old, new) in enumerate(zip(base["attributes"], alternative["attributes"], strict=True)):
        if not old["appropriate"] or BOLD.search(old["attribute"]):
            continue
        old_vote, new_vote = (row["secondary"].get(index) for row in (base, alternative))
        if old_vote == 1 and new_vote != 1:
            return 0
        gains += int(old["follow"] == 0 and new["follow"] == 1 and old_vote == 0 and new_vote == 1)
    return gains


def record_headroom(baseline, pools, corroborate=False):
    totals, choices = defaultdict(Counter), defaultdict(set)
    profiles = defaultdict(set)
    for base in baseline:
        uid = base["uid"]
        base_quality = measures(base)
        for name, pool in pools.items():
            current = totals[name]
            options = [row for row in pool[uid] if protect(base, row)]
            key = (lambda row: corroborated_gain(base, row)) if corroborate else (lambda row: measures(row)["nonbold"])
            best = max([base, *options], key=key)
            new_quality = measures(best)
            current.update({f"base_{metric}": index for metric, index in base_quality.items()})
            current.update({f"oracle_{metric}": index for metric, index in new_quality.items()})
            gain = new_quality["nonbold"] - base_quality["nonbold"]
            current.update(starts=1, winning_starts=int(gain > 0))
            if corroborate:
                current["corroborated_slots"] += corroborated_gain(base, best)
            if gain:
                choices[name].add(uid)
                profiles[name].add(base["profile_group"])
    result = {}
    for name, row in totals.items():
        result[name] = dict(row) | {"winning_tasks": len(choices[name]), "winning_profiles": len(profiles[name])}
    return result


def bind_secondary_grades(draws):
    if not (CENSUS / "TERMINAL").is_file():
        raise ValueError("The saved second-evaluator census has not settled")
    plan = run.read(CENSUS / "PLAN_PRIVATE.json")
    protocol_sha = sha(plan["protocol"])
    votes = {key: {"yes": 1, "no": 0}[value] for key, value in plan["cached"].items()}
    for job in plan["units"]:
        if job["unit"]["protocol_sha256"] != protocol_sha:
            raise ValueError("A census unit differs from the frozen protocol")
        row, value = receipt(job, CENSUS)
        if row and value in ("yes", "no"):
            if row["reference_config_sha256"] != plan["service_sha256"]:
                raise ValueError("Secondary scorer service does not match the census")
            votes[sha(job["request"])] = value == "yes"
    seed = bytes.fromhex((PRIVATE / "SEED_PRIVATE").read_text())
    slots = {row["pair"]: row for row in plan["slots"]}
    for item in draws:
        item["secondary"] = {}
        for index, attr in enumerate(item.get("attributes", ())):
            if not attr["appropriate"] or BOLD.search(attr["attribute"]):
                continue
            slot_id = token(seed, "census-slot", item["uid"], item["draw"], index)[:24]
            reference = slots[slot_id]["arms"][item["method"]]
            if reference["original"] != attr["follow"]:
                raise ValueError("Secondary-score assignment disagrees with the original grade")
            item["secondary"][index] = votes.get(reference["request_sha256"])
    return sha(plan)


def audit(draws, context):
    units = {(row["uid"], row["method"], row["draw"]): row for row in draws}
    uids = sorted({row["uid"] for row in draws})
    methods = (run.GATE, run.PAPER)
    complete = [uid for uid in uids if all(
        units[uid, arm, draw]["old_strict_score"] for arm in methods for draw in run.REPEATS
    )]
    if not complete:
        raise ValueError("No jointly complete repeated task")
    gate = {uid: [units[uid, run.GATE, draw] for draw in run.REPEATS] for uid in complete}
    selectivity = {uid: [units[uid, run.PAPER, draw] for draw in run.REPEATS] for uid in complete}
    pools = {
        "first_gate_and_two_selectivity": {uid: [gate[uid][0], *selectivity[uid][1:]] for uid in complete},
        "same_gate_prompt": gate,
        "all_six": {uid: [*gate[uid], *selectivity[uid]] for uid in complete},
    }
    for pool in pools.values():
        for rows in pool.values():
            for row in rows:
                if (not row["answer"] or row["old_completeness"] is None
                        or any(attr["follow"] is None for attr in row["attributes"])):
                    raise ValueError("A supposedly complete draw lacks verified fields")
    first = [gate[uid][0] for uid in complete]
    all_gate = [row for rows in gate.values() for row in rows]
    census_sha = bind_secondary_grades(draws)
    never_gate, sometimes_gate, always_gate = Counter(), Counter(), Counter()
    secondary_on_never = Counter()
    for rows in gate.values():
        for index, slots in enumerate(zip(*(row["attributes"] for row in rows), strict=True)):
            if not slots[0]["appropriate"] or BOLD.search(slots[0]["attribute"]):
                continue
            follows = sum(row["follow"] for row in slots)
            bucket = never_gate if follows == 0 else always_gate if follows == len(slots) else sometimes_gate
            bucket[rows[0]["profile_group"]] += 1
            if follows == 0:
                other = [row["secondary"].get(index) for row in rows]
                state = "at_least_one_follow" if 1 in other else "missing" if None in other else "never_follows"
                secondary_on_never[state] += 1

    all_start_pools = {name: pools[name] for name in ("same_gate_prompt", "all_six")}
    first_results = record_headroom(first, pools)
    any_results = record_headroom(all_gate, all_start_pools)
    return {
        "source_plan_sha256": context["input_plan_sha256"],
        "allocated_tasks": len(uids),
        "common_three_draw_tasks": len(complete),
        "common_profiles": len({row["profile_group"] for row in first}),
        "unique_nonbold_slots_per_task": {
            name: {"slots": count.total(), "profiles": len(count)}
            for name, count in (("never_gate", never_gate), ("sometimes_gate", sometimes_gate),
                                ("always_gate", always_gate))
        },
        "secondary_judge_on_persistent_primary_misses": dict(secondary_on_never),
        "reference_first_gate_draw": first_results,
        "reference_each_gate_draw": any_results,
        "corroborated_by_saved_secondary_scorer": {
            "first_gate_draw": record_headroom(first, pools, corroborate=True),
            "each_gate_draw": record_headroom(all_gate, all_start_pools, corroborate=True),
        },
        "secondary_census_sha256": census_sha,
        "physical_requests_added": 0,
        "oracle_only": True,
    }


if __name__ == "__main__":
    print(json.dumps(audit(*inventory()), indent=2, sort_keys=True))
