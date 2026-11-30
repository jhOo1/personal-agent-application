"""Check common support for a subsequent native-contract comparison without sending requests."""

from collections import Counter, defaultdict
import json

from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from qamc.contextual_match.rpr_appendix_per_persona import estimator_requests
from renderer_cross import appendix_task, exact_receipts
from trial_contract import figure
import trial_delivery as trial


def alternate_inputs(card, bridge):
    task, shown = card["task"], card["shown"]
    if task["current_context"] or task["facts"]:
        return "separate_context_or_facts", {}
    if len(shown) == 1:
        return "singleton_strict_figure", {}
    native = card["wire"]
    if card["domain"] == "RPEval":
        template = bridge.blobs["GEPA"].decode()
        system = bridge.render([x["text"] for x in shown], native["model"], template)
        writer = trial.parent.wire(system, task["query"], native["max_tokens"])
    elif shown:
        requests = estimator_requests(appendix_task(task, shown))
        if set(requests) != {"MLE", "IPE"}:
            raise ValueError("unexpected per-persona estimation contract")
        return "needs_alternate_estimates", requests
    else:
        writer = figure(task, shown, {})
    writer.update({key: value for key, value in native.items() if key != "messages"})
    if set(writer) != set(native):
        raise ValueError("different native transport fields")
    return "alternate_writer_constructed", {"writer": writer}


def measure():
    plan = trial.read(trial.PRIVATE / "FROZEN.json")
    bridge = PersistAuthorBridge(trial.HERE.parents[2] / "literature/qamc_pa_v1/PersistBench")
    groups, alternatives = defaultdict(Counter), {}
    for card in plan["rows"]:
        disposition, requests = alternate_inputs(card, bridge)
        groups[card["domain"]][disposition] += 1
        alternatives.update({(card["uid"], role): wire for role, wire in requests.items()})
    cached, held = exact_receipts(alternatives, plan["service"])
    return {"support": groups, "logical_alternate_preparation_or_writer_requests": len(alternatives),
            "exact_archive_wire_hits": len(cached), "matching_old_unusable_wires_held": len(held),
            "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, sort_keys=True))
