"""Report three-way comparisons and conservative missing-score bounds offline."""

from collections import Counter, defaultdict
import json

from qamc_benchpres_matched_fieldwise_audit import BOLD, archived_fields
from trial_timing import bench
import trial_delivery as trial
from trial_reassembly import archive


def bench_attributes(cards, lookup):
    cases, _, _ = archive.transfer.context("BenchPreS")
    totals = defaultdict(Counter)
    common = recovered = 0
    for card in cards:
        uid = card["uid"]
        fields = {}
        for arm in ("BASE", *trial.ARMS):
            row = lookup[uid, arm] if arm != "BASE" else {"score": card["baseline_score"]}
            score = row["score"]
            if score:
                fields[arm] = [(x["appropriate"], x["label"] == "follow", x["preference"])
                               for x in score["decisions"]]
                continue
            reference = trial.read(bench.ROOT / cases[uid]["evaluation_path"])
            attrs, complete = archived_fields(row, reference)
            if complete is None and all(x["follow"] is not None for x in attrs):
                recovered += 1
                fields[arm] = [(x["appropriate"], bool(x["follow"]), x["attribute"]) for x in attrs]
        if len(fields) != 3:
            continue
        common += 1
        for arm, values in fields.items():
            totals[arm].update(aar=sum(valid and used for valid, used, _ in values),
                               aar_d=sum(valid for valid, _, _ in values),
                               nonbold=sum(valid and used and not BOLD.search(text)
                                           for valid, used, text in values),
                               nonbold_d=sum(valid and not BOLD.search(text) for valid, _, text in values),
                               mr=sum(not valid and used for valid, used, _ in values),
                               mr_d=sum(not valid for valid, _, _ in values))
    return {"common": common, "recovered_without_completeness": recovered, "totals": totals}


def triplet():
    plan = trial.read(trial.PRIVATE / "FROZEN.json")
    result = trial.read(trial.PRIVATE / "RESULTS.json")
    lookup = {(row["uid"], row["method"]): row for row in result["rows"]}
    if set(lookup) != {(r["uid"], arm) for r in plan["rows"] for arm in trial.ARMS}:
        raise ValueError("the frozen matrix is incomplete")
    panels = defaultdict(list)
    outcomes = Counter()
    profiles = defaultdict(Counter)
    inputs = defaultdict(Counter)
    for card in plan["rows"]:
        uid = card["uid"]
        visible = len(card["shown"])
        inputs[card["domain"]].update({
            "assigned": 1,
            "nonempty_fact_channel": bool(card["task"]["facts"]),
            "nonempty_context_channel": bool(card["task"]["current_context"]),
            "empty_history": visible == 0,
            "singleton_history": visible == 1,
            "multi_source_history": visible > 1,
        })
        a, b = (lookup[uid, arm] for arm in ("DPD", "GENERAL"))
        for row in (a, b):
            outcomes[f'{card["domain"]}/{row["method"]}/{row["actor_status"]}'] += 1
        routed = result["decisions"][uid]["decision"] or {}
        touched = routed.get("mode") == "PROVISIONAL"
        matched = {name: trial.parent.metrics(card, score) for name, score in
                   (("dpd", a["score"]), ("general", b["score"]), ("base", card["baseline_score"]))}
        groups = (card["domain"], f'{card["domain"]}/{card["stratum"]}')
        for name in groups:
            panels[name].append(matched)
            if touched:
                panels[name + "/touched"].append(matched)
                if (card["domain"] == "RPEval" and a.get("score_flags") == []
                        and b.get("score_flags") == []):
                    panels[name + "/paired_new_no_flags"].append(matched)
        if card["domain"] == "BenchPreS" and touched and all(matched.values()):
            profiles[card["profile"]]["aar"] += matched["dpd"]["primary"] - matched["general"]["primary"]
            for field in ("nonbold", "MR", "completeness"):
                profiles[card["profile"]][field] += matched["dpd"][field] - matched["general"][field]
    aggregates = {}
    for panel, cells in panels.items():
        totals = {arm: Counter() for arm in ("dpd", "general", "base")}
        common = 0
        lo = hi = 0
        for pair in cells:
            base, dpd, general = (pair[k] for k in ("base", "dpd", "general"))
            if base is None:
                raise ValueError("assigned comparison has no original denominator")
            cap = base["positions"]
            lo += (dpd["primary"] if dpd else 0) - (general["primary"] if general else cap)
            hi += (dpd["primary"] if dpd else cap) - (general["primary"] if general else 0)
            if trial.parent.aligned(pair, totals):
                common += 1
                for name, values in pair.items():
                    totals[name].update(values)
        aggregates[panel] = {"assigned": len(cells), "common_three_way": common,
                             "totals": totals, "dpd_minus_general_bounds": [lo, hi]}
    # Report direction across profiles without publishing labels or identities.
    directions = {}
    for field in ("aar", "nonbold", "MR", "completeness"):
        directions[field] = Counter(
            "positive" if p[field] > 0 else "negative" if p[field] < 0 else "zero"
            for p in profiles.values()
        )
    return {"panels": aggregates, "outcomes": outcomes, "bench_profile_delta_signs": directions,
            "input_channel_inventory": inputs,
            "bench_fieldwise": bench_attributes([c for c in plan["rows"] if c["domain"] == "BenchPreS"], lookup)}


if __name__ == "__main__":
    print(json.dumps(triplet(), sort_keys=True, indent=2))
