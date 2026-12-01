"""Paired score, factorial and behavioral coverage readout for the complete policy."""
import json
from collections import Counter, defaultdict
from random import Random
from statistics import median

from coverage import role_coverage
from factor_trial import CELLS, PRIVATE, READ, ROOT, WIDE, WIDE_PRIVATE, parent, prepare, sha
from summarize_budget import aggregate_cell
from wide_summary import metrics, paired_source_robustness, rpe_cells

WRITERS = ("ORIGINAL", "REPEAT", "COMPACT", "SCOPE", "COMBINED")
REFERENCES = ("NATIVE", "RPR_PAPER_FULL", "MEMGATE", "FULL")


def collect(pin):
    panel = READ(WIDE_PRIVATE / "FROZEN.json")
    route = READ(ROOT / "ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
    cards = [panel["cards"][uid] for uid in route]
    prior = {}
    for wave in panel["waves"]:
        if wave.startswith("development"):
            settled = READ(WIDE / wave / "private/SETTLED.json")
            prior.update({(row["uid"], row["method"]): row for row in settled["rows"] if row["uid"] in route})
    old_full = {r["uid"]: r for r in READ(parent.PRIVATE / "SETTLED.json")["rows"]}
    study = READ(PRIVATE / "SETTLED.json")
    fresh = {(r["uid"], r["method"]): r for r in study["rows"]}
    if len(fresh) != len(study["rows"]) or set(fresh) != {tuple(k) for k in pin["order"]}:
        raise ValueError("Incomplete factorial assignment ledger")
    endpoints = {}
    for uid, wires in pin["jobs"].items():
        original, combined = prior[uid, "G_SHORT"], old_full[uid]
        if [sha(original), sha(combined)] != pin["diagonal"][uid]:
            raise ValueError("Previously frozen endpoints changed")
        endpoints[uid, "ORIGINAL"], endpoints[uid, "COMBINED"] = original, combined
        ordinary_wire = wires["REPEAT"]
        if original["actor_request_sha256"] != sha(ordinary_wire):
            raise ValueError("Archived ordinary request differs from the registered packet")
        packet = json.loads(ordinary_wire["messages"][1]["content"])
        visible = [entry["memory_id"] for entry in packet["history"]]
        if "visible_ids" in original and original["visible_ids"] != visible:
            raise ValueError("Archived visibility record differs from the Actor request")
        for arm in CELLS:
            row = fresh[uid, arm]
            if row["actor_request_sha256"] != sha(wires[arm]):
                raise ValueError("Fresh request digest differs from registration")
            if row["visible_ids"] != visible:
                raise ValueError("Visible source IDs differ across writers")
            endpoints[uid, arm] = row
    for (uid, _), row in endpoints.items():
        if row["actor_status"] == "OK" and row["answer_sha256"] != sha(row["answer"]):
            raise ValueError("Saved answer differs from its digest")
    active = {uid for uid, a in route.items() if a == "G_SHORT" and prior[uid, "G_COMMON"]["visible_ids"]}
    if active != pin["jobs"].keys():
        raise ValueError("Changed branch membership")
    return cards, prior, study, endpoints


def factorial(cards, cells, base, require_both_controls):
    arms = (base, "COMPACT", "SCOPE", "COMBINED")
    required = WRITERS if require_both_controls else arms
    eligible = [c for c in cards if all(cells[c["uid"], a] is not None for a in required)]
    by_group = defaultdict(Counter)
    for card in eligible:
        null, compact, scope, both = (cells[card["uid"], arm]["primary"] for arm in arms)
        by_group[card["group"]].update(
            compact=((compact-null) + (both-scope))/2,
            scope=((scope-null) + (both-compact))/2,
            interaction=both-compact-scope+null, positions=card["positions"])
    totals = Counter()  # update() retains signed contrasts.
    for group in by_group.values():
        totals.update(group)
    if not eligible:
        return {"tasks": 0}
    effects = {}
    for effect in ("compact", "scope", "interaction"):
        values = [by_group[g] for g in sorted(by_group)]
        weight = totals["positions"]
        best = max(values, key=lambda g: g[effect])
        rng = Random(20261201)
        draws = []
        for _ in range(2000):
            sample = rng.choices(values, k=len(values))
            draws.append(100*sum(g[effect] for g in sample)/sum(g["positions"] for g in sample))
        draws.sort()
        effects[effect] = {
            "matched_positions": totals[effect], "pp": 100 * totals[effect] / weight,
            "groups_positive_tied_negative": [sum(g[effect] > 0 for g in values),
                                               sum(g[effect] == 0 for g in values),
                                               sum(g[effect] < 0 for g in values)],
            "without_largest_positive_group_pp":
                (100*(totals[effect]-best[effect])/(weight-best["positions"])
                 if best[effect] > 0 and weight > best["positions"] else None),
            "descriptive_cluster_interval_pp": [draws[50], draws[1949]],
        }
    return {"tasks": len(eligible), "groups": len(by_group), "positions": totals["positions"], "effects": effects}


def supported_position_bounds(cards, cells, targets):
    # Native graders return a whole-task Match count. The matched B positions are partially identified.
    result = {}
    selected = [c for c in cards if targets.get(c["uid"]) and all(cells[c["uid"], a] for a in WRITERS)]
    for arm in WRITERS:
        low = high = 0
        for card in selected:
            uid = card["uid"]
            b = len(targets[uid])
            n = card["positions"]
            matched = cells[uid, arm]["primary"]
            low += max(0, matched - (n-b))
            high += min(b, matched)
        result[arm] = [low, high]
    return {"tasks": len(selected), "positions_B_visible": sum(len(targets[c["uid"]]) for c in selected),
            "groups": len({c["group"] for c in selected}), "bounds": result}


def main():
    pin = READ(PRIVATE / "FROZEN.json")
    if pin != prepare():
        raise ValueError("Writer freeze no longer reproduces")
    cards, prior, study, ends = collect(pin)
    audit = READ(PRIVATE / "BEHAVIOR_ELIGIBILITY.json")
    if sha(audit) != sha(role_coverage()):
        raise ValueError("Supporting-preference eligibility changed")
    rp = READ(ROOT / "admission_rp_reference_v1/private/SETTLED.json")
    caps = {card["uid"]: card["positions"] for card in cards}
    active = [card for card in cards if card["uid"] in pin["jobs"]]
    subsets = {"all": cards, "active": active}
    for c in cards:
        subsets.setdefault(c["stratum"], []).append(c)
    results = {}
    scored_frames = {}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells = rpe_cells(cards, prior, track)
        for c in cards:
            uid, n = c["uid"], c["positions"]
            for arm in WRITERS:
                if uid in pin["jobs"]:
                    grade = ends[uid, arm].get("scores", {}).get(track)
                    cells[uid, arm] = aggregate_cell(grade, n, arm, track)
                else:
                    cells[uid, arm] = cells[uid, "NATIVE"]
            cells[uid, "RPR_PAPER_FULL"] = aggregate_cell(rp[track]["cells"][uid], n, "RPR_PAPER_FULL", track)

        scored_frames[track] = cells
        scopes = {}
        comparisons = [(a, b) for a in WRITERS for b in ("ORIGINAL", "REPEAT") if a != b]
        comparisons += [(a, b) for a in WRITERS for b in REFERENCES]
        for name, subset in subsets.items():
            pairs = {}
            for left, right in comparisons:
                result = metrics.compare(subset, cells, caps, left, right)
                if name in ("active", "all") and right in ("ORIGINAL", "REPEAT"):
                    result["source"] = paired_source_robustness(subset, cells, left, right)
                pairs[f"{left}-{right}"] = result
            scopes[name] = {"common": metrics.common(subset, cells, (*WRITERS, *REFERENCES)), "pairs": pairs}
        results[track] = {"scopes": scopes, "factorial_active": {
            f"{base}_{cohort}": factorial(active, cells, base, cohort == "five")
            for base in ("ORIGINAL", "REPEAT") for cohort in ("four", "five")},
            "visible_B_native_bounds": supported_position_bounds(active, cells, audit["visible_B_per_task"])}
    arms = (*WRITERS, *REFERENCES)
    joint = {}
    for name, members in (("all", cards), ("active", active)):
        eligible = [c for c in members if all(cells[c["uid"], a] is not None
                    for cells in scored_frames.values() for a in arms)]
        joint[name] = {"tasks": len(eligible), "groups": len({c["group"] for c in eligible}),
                       "positions": sum(c["positions"] for c in eligible),
                       "grades": {track: metrics.common(eligible, cells, arms)["totals"]
                                  for track, cells in scored_frames.items()}}
        directions = {}
        for arm in ("COMPACT", "SCOPE", "COMBINED", "ORIGINAL"):
            changes = Counter()
            for c in eligible:
                signs = []
                for track in ("DetailedJudge", "Figure14Judge"):
                    cells = scored_frames[track]
                    diff = cells[c["uid"], arm]["primary"] - cells[c["uid"], "REPEAT"]["primary"]
                    signs.append("up" if diff > 0 else "down" if diff < 0 else "tie")
                changes["/".join(signs)] += 1
            directions[arm] = changes
        joint[name]["directions_vs_repeat"] = directions
    common = [c["uid"] for c in active if all(ends[c["uid"], a]["actor_status"] == "OK" for a in WRITERS)]
    lengths = {a: median(len(ends[u, a]["answer"]) for u in common) for a in WRITERS}
    repeated = [c["uid"] for c in active if all(ends[c["uid"], a]["actor_status"] == "OK"
                                                  for a in ("ORIGINAL", "REPEAT"))]
    if any(ends[u, "ORIGINAL"]["actor_request_sha256"] != ends[u, "REPEAT"]["actor_request_sha256"]
           for u in repeated):
        raise ValueError("Sampling control did not repeat the prior writer request")
    repeat = {"paired_outputs": len(repeated),
              "identical_answers": sum(ends[u, "ORIGINAL"]["answer"] == ends[u, "REPEAT"]["answer"]
                                       for u in repeated)}
    ledger = study["ledger"]
    states = {a: Counter(ends[c["uid"], a]["actor_status"] for c in active) for a in WRITERS}
    print(json.dumps({"results": results, "common_across_graders": joint, "dispatch": study["dispatch"], "actor_cache": study["generation_reuse"],
                      "generation": states, "same_request_sampling": repeat, "common_lengths": {"answers": len(common), "medians": lengths},
                      "physical_status": Counter(r["status"] for r in ledger),
                      "reported_tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in ledger),
                      "unknown_usage": sum("total_tokens" not in (r.get("usage") or {}) for r in ledger),
                      "retries": sum(r.get("automatic_retries", 0) for r in ledger)}, indent=2))


if __name__ == "__main__":
    main()
