"""Check the provenance of the task plan retained when closing history at the writer."""
from collections import Counter, defaultdict
import json

from archive import find_draws
from closure_audit import HERE, build_cards
from open_contract import ROOT, ext, sha
from prepare_inputs import jobs_for
from receipts import receipt


def main():
    cards, service = build_cards()
    wires = {}
    expected = {}
    for uid, card in cards.items():
        packet = json.loads(card["closed_wire"]["messages"][1]["content"])
        wire = jobs_for({"task": packet["task"]}, "ExtensionPlan")
        if json.loads(wire["messages"][1]["content"]) != {"task": packet["task"]}:
            raise ValueError("Unexpected planner fields")
        wires[uid] = wire
        expected[uid] = packet["task_expert"]

    found = find_draws(wires, service, set(cards), HERE.name)
    development = defaultdict(list)
    for path in sorted((ROOT / "unified_development_panel_v1").glob("development-[0-9][0-9]/private/ExtensionPlan_ARCHIVE.json")):
        for uid, kind, result in json.loads(path.read_bytes()):
            if uid not in cards or kind != "PLAN" or result["request_sha256"] != sha(wires[uid]):
                raise ValueError("Archived development plan has a different input")
            development[result["request_sha256"]].append((uid, result))
    domains = {}
    for uid, wire in wires.items():
        counts = domains.setdefault(cards[uid]["domain"], Counter())
        counts["allocated"] += 1
        counts["nonnull_at_writer"] += expected[uid] is not None
        matched = set()
        for ref in found.get(sha(wire), []):
            response = receipt(ref["path"], wire, service)
            plan = None
            if response["status"] == "OK":
                try:
                    plan = ext.SHARED["task_plan"](response["answer"])
                except (TypeError, ValueError, KeyError, AttributeError):
                    pass
            if plan == expected[uid]:
                matched.add("same_task_or_source_slot" if ref["uid"] == uid else "identical_wire_in_other_slot")
        linked = [r for _, r in development.get(sha(wire), [])]
        for result in linked:
            try:
                parsed = ext.SHARED["task_plan"](result["answer"]) if result["status"] == "OK" else None
            except (TypeError, ValueError, KeyError, AttributeError):
                parsed = None
            if parsed == expected[uid]:
                matched.add("registered_development_response_only")
        key = ("same_task_or_source_slot" if "same_task_or_source_slot" in matched
               else "identical_wire_in_other_slot" if "identical_wire_in_other_slot" in matched
               else "registered_development_response_only" if matched else "unmatched")
        counts[key] += 1
    result = {"task_plan_request_contract": "current task only, with query, facts and current_context",
              "physical_matches_require_same_service": True, "cloud_requests": 0,
              "tasks": len(cards), "distinct_planner_requests": len({sha(w) for w in wires.values()}),
              "by_benchmark": domains}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
