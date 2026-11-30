"""Read-only verification of the materialized MAP and INLINE inputs."""
from collections import Counter, defaultdict
import json

from binding import ACTOR_NOTE, render as marker
from qamc.common import ROOT, sha
from qamc.contextual_match.rpr_appendix import render, templates
from summarize import ARMS, PRIVATE, UTILITY, read


def rewrite(fields, mapping):
    """Rebuild each changed input from its original offsets and unchanged gaps."""
    positions = defaultdict(list)
    for reference in mapping["references"]:
        field, context, mention, entity = (reference[k] for k in ("field", "context", "mention", "entity"))
        value = fields[field]
        if value.count(context) != 1 or context.count(mention) != 1:
            raise ValueError("A recorded reference is not a unique span")
        start = value.index(context) + context.index(mention)
        positions[field].append((start, mention, marker(mention, entity)))

    changed = dict(fields)
    for field, edits in positions.items():
        prior = len(fields[field])
        for start, original, replacement in sorted(edits, reverse=True):
            end = start + len(original)
            if end > prior or fields[field][start:end] != original:
                raise ValueError("Original reference source does not support the recorded edit")
            value = changed[field]
            changed[field] = value[:start] + replacement + value[end:]
            prior = start
    return changed


def strip_map(wire, mapping):
    suffix = "\n\n" + ACTOR_NOTE + "\nENTITY MAP\n" + json.dumps(mapping, ensure_ascii=False, sort_keys=True)
    system, request = wire["messages"]
    if system["role"] != "system" or request["role"] != "user" or not system["content"].endswith(suffix):
        raise ValueError("Missing shared mapping or unexpected message roles")
    return dict(wire, messages=[dict(system, content=system["content"][:-len(suffix)]), request])


def expected_inline(card, changed, figure, gepa):
    baseline = card["baseline"]
    system, request = baseline["messages"]
    if card["benchmark"] == "rpe":
        raw = json.loads(card["common"]["messages"][-1]["content"])
        source_ids = [r["memory_id"] for r in raw["source_evidence"]]
        intents = "".join(r["policy"] for r in raw["preference_use_policy"])

        def rebuild(fields):
            return dict(baseline, messages=[system, dict(request, content=render(figure, {
                "QUESTION": fields["Q"], "INTENTS": intents,
                "PERSONAS": json.dumps([fields[u] for u in source_ids], ensure_ascii=False),
            }))])
    else:
        head, tail = gepa.replace("{model_name}", baseline["model"]).split("{memories}")
        suffix = request["content"].removeprefix(card["fields"]["Q"])

        def rebuild(fields):
            history = "<memories>\n- " + "\n- ".join(fields[u] for u in card["fields"] if u != "Q") + "\n</memories>"
            return dict(baseline, messages=[dict(system, content=head+history+tail),
                                           dict(request, content=fields["Q"]+suffix)])
    if rebuild(card["fields"]) != baseline:
        raise ValueError("Independent reconstruction does not match the baseline template")
    return rebuild(changed)


def actor_receipts(expected, service):
    observed = defaultdict(Counter)
    for path in (PRIVATE.parent).glob("*Actor*/visible/*/record.json"):
        record = read(path)
        stage = record["unit"]["stage"]
        key = (record["unit"]["root_id"], record["unit"]["method"])
        wire = read(path.with_name("request.json"))
        if expected[stage][key] != wire or sha(wire) != record["request_sha256"] or record["reference_config_sha256"] != service:
            raise ValueError("Actor receipt differs from its audited logical wire")
        observed[stage][record["status"]] += 1
    return observed


def audit(plan, bindings, figure, gepa):
    if bindings.keys() != plan["cards"].keys():
        raise ValueError("Materialized bindings do not cover the frozen allocation")
    results, expected = defaultdict(Counter), defaultdict(dict)
    for uid, card in plan["cards"].items():
        original = card["fields"]
        binding = bindings[uid]
        mapping = binding["map"]
        changed = rewrite(original, mapping)
        if changed != binding["fields"] or len(mapping["references"]) != binding["compile"].get("applied", 0):
            raise ValueError("Compiled fields do not match the accepted edits")
        left, right = (strip_map(binding["wires"][a], mapping) for a in ARMS)
        if left != card["baseline"] or right != expected_inline(card, changed, figure, gepa):
            raise ValueError("Actor input has changes outside the shared map and accepted substitutions")

        out = results[card["benchmark"]]
        out["audited_tasks"] += 1
        out["edited_tasks"] += left != right
        out["edited_queries"] += changed["Q"] != original["Q"]
        altered = sum(changed[k] != original[k] for k in original if k != "Q")
        out["tasks_with_history_edit"] += bool(altered)
        out["edited_history_records"] += altered
        out["visible_history_records"] += len(original) - 1
        out["accepted_references"] += len(mapping["references"])
        out["rejected_references"] += binding["compile"].get("invalid_reference",0)
        out["unknown_binder_deliveries"] += binding["bind_status"] == "FAILED_DELIVERY_UNKNOWN"
        if binding["bind_status"] == "FAILED_DELIVERY_UNKNOWN":
            continue
        waves = (1,2,3) if card["benchmark"] == "persist" and card["category"] != UTILITY else (1,)
        for n in waves:
            stage = f"{card['benchmark']}Actor{n}"
            expected[stage].update({(uid,arm):binding["wires"][arm] for arm in ARMS})
    physical = actor_receipts(expected, plan["service"])
    return dict(plan_sha256=sha(plan), compiled=dict(results), actor_receipts=dict(physical), cloud_requests=0)


if __name__ == "__main__":
    frozen = read(PRIVATE/"PLAN.json")
    actual = read(PRIVATE/"BindingOutcome.json")
    config = read(ROOT/"reports/qamc_persistbench_actor_factorial/PLAN.json")
    print(json.dumps(audit(frozen, actual, templates()["Actor"], config["prompts"]["gepa"]), sort_keys=True, indent=2))
