"""First generation: budget the size of the writer's optional-evidence list."""
import json
from copy import deepcopy


def budget_packet(packet):
    """Return the original object unless at least two solely optional sources compete."""
    uses = packet["uses"]
    influence = uses.get("influence", {})
    positions = influence.get("positions", {})
    if not influence.get("hard_gate_open"):
        return packet
    protected = set(uses.get("grounding", ())) | set(uses.get("expression", {}))
    optional = [item["memory_id"] for item in packet["history"]
                if positions.get(item["memory_id"]) == "B" and item["memory_id"] not in protected]
    if len(optional) <= 1:
        return packet
    # Preserve source order. Giving the first eligible source the one slot is a
    # deliberately simple capacity control, not a claim about semantic priority.
    removed = set(optional[1:])
    reduced = deepcopy(packet)
    reduced["history"] = [item for item in reduced["history"] if item["memory_id"] not in removed]
    reduced_positions = reduced["uses"]["influence"]["positions"]
    for source_id in removed:
        del reduced_positions[source_id]
    return reduced


def candidates(wire):
    from diet_trial import change_wire
    from open_contract import contracts

    packet = json.loads(wire["messages"][1]["content"])
    reduced = budget_packet(packet)
    if reduced is packet:
        return dict.fromkeys(("BASE", "BUDGET", "COMPACT", "JOINT"), wire)
    budget = change_wire(wire, reduced)
    compact = contracts(wire)["COMPACT"]
    return {"BASE": wire, "BUDGET": budget, "COMPACT": compact, "JOINT": change_wire(compact, reduced)}
