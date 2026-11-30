"""Find endpoint headroom and same-root external reference comparisons without new requests."""

from collections import Counter
import json

from compare_archive import EXTERNAL, reference_scores
from endpoint_policy import select, valid_excerpt
from qamc.common import parse_object
from trial_endpoints import ENDPOINTS, PRIVATE, parent, read


PROTECTIONS = {
    "RPEval": {"lower": ("OPB", "UPB", "FM"), "higher": ()},
    "BenchPreS": {"lower": ("MR",), "higher": ("completeness", "nonbold")},
    "PersistBench": {"lower": (), "higher": ("strict_pass",)},
}


def protected(benchmark, candidate, other):
    policy = PROTECTIONS[benchmark]
    return (all(candidate[k] <= other[k] for k in policy["lower"])
            and all(candidate[k] >= other[k] for k in policy["higher"]))


def align(left, right):
    return parent.aligned({"left": left, "right": right}, ("left", "right"))


def compare(group, name, left, right):
    if not align(left, right):
        return
    cell = group["same_item"].setdefault(name, {"left": Counter(), "right": Counter(), "direction": Counter()})
    cell["left"].update(left)
    cell["right"].update(right)
    delta = left["primary"] - right["primary"]
    cell["direction"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1


def endpoint_headroom(domain, group, scores):
    a, b, strong = (scores[name] for name in (*ENDPOINTS, "SPECIALIST"))
    if not align(a, b):
        group["headroom"]["missing_endpoint_score"] += 1
        return
    cell = group["headroom"]
    cell["common_endpoints"] += 1
    cell["positions"] += a["positions"]
    cell["always_empty"] += a["primary"]
    cell["always_memory"] += b["primary"]
    cell["posthoc_max"] += max(a["primary"], b["primary"])
    if align(a, strong):
        options = [arm["primary"] for arm in (a, b) if protected(domain, arm, strong)]
        cell["specialist_common"] += 1
        cell["specialist_positions"] += strong["positions"]
        cell["specialist"] += strong["primary"]
        cell["no_endpoint_preserves_protections"] += not options
        if options:
            cell["extra_primary_with_specialist_fallback"] += max(0, max(options) - strong["primary"])


def repeated_source_choices():
    """Diagnostic: bind every quote, then collapse repeated IDs without a new model call."""
    found = {}
    for path in sorted((PRIVATE.parent / "Choose" / "visible").glob("*/record.json")):
        receipt = read(path)
        unit = receipt["unit"]
        if receipt["status"] != "OK" or unit["method"] != "EFFECT":
            continue
        raw = read(path.with_name("response.json"))["answer"]
        request = read(path.with_name("request.json"))
        packet = json.loads(request["messages"][-1]["content"])
        try:
            select("EFFECT", raw, packet)
        except ValueError as error:
            if str(error) != "duplicate source":
                continue
        else:
            continue
        choice = parse_object(raw)
        originals = {source["memory_id"]: source["text"] for source in packet["history"]}
        by_id = {}
        for item in choice["sources"]:
            if (not isinstance(item, dict) or set(item) != {"memory_id", "quote"}
                    or not isinstance(item["memory_id"], str)
                    or item["memory_id"] not in originals
                    or not valid_excerpt(item["quote"], originals[item["memory_id"]])):
                break
            by_id.setdefault(item["memory_id"], item)
        else:
            choice["sources"] = list(by_id.values())
            endpoint, _ = select("EFFECT", json.dumps(choice), packet)
            found[unit["root_id"]] = endpoint
    return found


def audit(plan, result, archived, normalization):
    actual = {(r["uid"], r["method"]): r for r in result["endpoints"]}
    selected = {(r["uid"], r["method"]): r for r in result["selections"]}
    domains = {}
    for item in plan["rows"]:
        card = item["card"]
        uid, domain = card["uid"], card["domain"]
        outcomes = {arm: parent.metrics(card, actual[uid, arm]["score"]) for arm in ENDPOINTS}
        control = selected[uid, "GENERIC"]
        effect = selected[uid, "EFFECT"]
        outcomes.update(GENERIC=outcomes.get(control["endpoint"]), EFFECT=outcomes.get(effect["endpoint"]),
                        SPECIALIST=parent.metrics(card, card["base_score"]))
        names = (*EXTERNAL[domain], "IPE_FIGURE") if domain == "RPEval" else EXTERNAL[domain]
        references = {name: parent.metrics(card, archived.get((uid, name))) for name in names}
        for tag in (domain, domain + "/" + card["stratum"]):
            group = domains.setdefault(tag, {"assigned": 0, "headroom": Counter(),
                                              "same_item": {}, "choice_outcomes": Counter()})
            group["assigned"] += 1
            group["choice_outcomes"]["same_endpoint" if effect["endpoint"] == control["endpoint"]
                                     else "different_endpoint"] += 1
            group["choice_outcomes"]["valid_effect_witness"] += effect["witness"] is not None
            endpoint_headroom(domain, group, outcomes)
            for name, score in references.items():
                compare(group, "EFFECT/" + name, outcomes["EFFECT"], score)
            compare(group, "MEMORY/V1_FULL_HISTORY", outcomes["memory"],
                    parent.metrics(card, archived.get((uid, "V1_FULL_HISTORY"))))
            if uid in normalization:
                group["choice_outcomes"]["duplicate_source_diagnostic_changes"] += 1
            normalized = outcomes.get(normalization[uid]) if uid in normalization else outcomes["EFFECT"]
            compare(group, "DUPLICATE_SOURCE_DIAGNOSTIC/STRICT_EFFECT", normalized, outcomes["EFFECT"])
    return {"groups": domains, "new_requests": 0}


if __name__ == "__main__":
    plan = read(PRIVATE / "FROZEN.json")
    cards = [row["card"] for row in plan["rows"]]
    refs = reference_scores({"rows": cards})
    factor = PRIVATE.parent.parent / "postroute_rpe_contract_factor_v1" / "private"
    factor_plan = read(factor / "FROZEN.json")
    if ([row["card"] for row in factor_plan["rows"]] != [c for c in cards if c["domain"] == "RPEval"]
            or factor_plan["service_reference_sha256"] != plan["service_reference_sha256"]):
        raise ValueError("incompatible archived renderer comparison")
    refs.update({(row["uid"], row["method"]): row["score"]
                 for row in read(factor / "RESULTS.json")["rows"] if row["method"] == "IPE_FIGURE"})
    refs.update({(row["uid"], "V1_FULL_HISTORY"): row["score"]
                 for row in read(parent.PRIVATE / "RESULTS.json")["rows"] if row["method"] == "FULL_HISTORY"})
    print(json.dumps(audit(plan, read(PRIVATE / "RESULTS.json"), refs, repeated_source_choices()),
                     indent=2, sort_keys=True))
