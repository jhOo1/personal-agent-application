"""Compare settled rebase arms and archived answers without dispatching requests."""

from collections import Counter
import json

from compare_archive import EXTERNAL, reference_scores
from trial_rebase import PRIVATE, parent, read


def add_pair(cell, left, right):
    cell["roots"] += 1
    cell["left"].update(left)
    cell["right"].update(right)
    delta = left["primary"] - right["primary"]
    cell["direction"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1


def pair_cell():
    return {"roots": 0, "left": Counter(), "right": Counter(), "direction": Counter()}


def audit(plan, result, references, author_labels):
    rows = {(row["uid"], row["method"]): row for row in result["rows"]}
    domains = {}
    for item in plan["rows"]:
        card, original = item["card"], item["reference"]
        uid, domain = card["uid"], card["domain"]
        groups = (domain, domain + "/" + card["stratum"])
        left, right = rows[uid, "TCR"], rows[uid, "GENERIC"]
        methods = (*EXTERNAL[domain], "IPE_FIGURE") if domain == "RPEval" else EXTERNAL[domain]
        targets = {"GENERIC": right["score"], "ADAPTIVE_V1": original["score"],
                   "SPECIALIST": card["base_score"],
                   **{name: references.get((uid, name)) for name in methods}}
        current = parent.metrics(card, left["score"])
        for group in groups:
            stats = domains.setdefault(group, {"wire_outcomes": Counter(), "pairs": {}, "rpe_visibility": Counter(),
                                               "unflagged": {}, "primary_delta_bounds": {},
                                               "stage_coverage": Counter()})
            exposure_differs = set(left["after_ids"]) != set(right["after_ids"])
            wire = ("same_request" if left["actor_request_sha256"] == right["actor_request_sha256"]
                    else "different_sources" if exposure_differs else "same_sources_different_request")
            stats["wire_outcomes"][wire] += 1
            for row in (left, right):
                stats["stage_coverage"][row["method"] + "/review/" + row["review_status"]] += 1
                stats["stage_coverage"][row["method"] + "/actor/" + row["actor_status"]] += 1
            if domain == "RPEval":
                for source, label in zip(card["sources"], author_labels[uid], strict=True):
                    source_id = source["memory_id"]
                    visibility = stats["rpe_visibility"]
                    visibility["available/" + label] += 1
                    visibility["ADAPTIVE_V1/" + label] += source_id in left["before_ids"]
                    for row in (left, right):
                        visibility[row["method"] + "/" + label] += source_id in row["after_ids"]
            flags = {"GENERIC": right.get("score_flags"), "ADAPTIVE_V1": original.get("score_flags"),
                     "SPECIALIST": card.get("base_flags")}
            anchor = parent.metrics(card, card["base_score"]) or parent.metrics(card, original["score"])
            for name, score in targets.items():
                ref = parent.metrics(card, score)
                common = parent.aligned({"left": current, "right": ref}, ("left", "right"))
                if common:
                    add_pair(stats["pairs"].setdefault(name, pair_cell()), current, ref)
                    if (domain == "RPEval" and name in flags
                            and left.get("score_flags") == [] and flags[name] == []):
                        add_pair(stats["unflagged"].setdefault(name, pair_cell()), current, ref)
                if name not in flags:
                    continue
                capacity = (current or ref or anchor)["positions"]
                bounds = stats["primary_delta_bounds"].setdefault(name, [0, 0])
                bounds[0] += (current["primary"] if current else 0) - (ref["primary"] if ref else capacity)
                bounds[1] += (current["primary"] if current else capacity) - (ref["primary"] if ref else 0)
    requests = {}
    for receipt in result["ledger"]:
        stage = receipt["unit"]["stage"]
        bucket = requests.setdefault(stage, {"count": 0, "reported_tokens": 0,
                                             "request_seconds_sum": 0.0})
        bucket["count"] += 1
        bucket["reported_tokens"] += (receipt.get("usage") or {}).get("total_tokens") or 0
        bucket["request_seconds_sum"] += receipt.get("elapsed_seconds") or 0
    return {"groups": domains, "original_requests": requests, "new_requests": 0}


if __name__ == "__main__":
    plan = read(PRIVATE / "FROZEN.json")
    archived = reference_scores({"rows": [row["card"] for row in plan["rows"]]})
    factor = PRIVATE.parent.parent / "postroute_rpe_contract_factor_v1" / "private"
    factor_plan = read(factor / "FROZEN.json")
    rebase_rpe_cards = [row["card"] for row in plan["rows"] if row["card"]["domain"] == "RPEval"]
    if (rebase_rpe_cards != [row["card"] for row in factor_plan["rows"]]
            or factor_plan["service_reference_sha256"] != plan["service_reference_sha256"]):
        raise ValueError("crossed render reference does not use the same panel or service")
    archived.update({(row["uid"], row["method"]): row["score"]
                     for row in read(factor / "RESULTS.json")["rows"] if row["method"] == "IPE_FIGURE"})
    ipe = read(parent.HERE.parent / "ipe_c_two_endpoint_completion_v1" / "RESULTS.json")
    labels = {row["uid"]: row["labels"] for row in ipe["rows"]}
    print(json.dumps(audit(plan, read(PRIVATE / "RESULTS.json"), archived, labels), indent=2, sort_keys=True))
