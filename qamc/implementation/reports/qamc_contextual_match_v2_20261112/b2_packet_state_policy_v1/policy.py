"""Execute a common writer policy from the as-received B2 packet and optional estimator replies."""
import json
from admission import eligible as needs_admission, writer_choice
from empty_delivery import ARMS, writer_options


def select_writer(task, wire, packet, replies, empty_contract):
    if json.loads(wire["messages"][1]["content"]) != packet:
        raise ValueError("Initial packet differs from writer input")
    if empty_contract not in ARMS:
        raise ValueError("Unknown empty writer")
    empty = writer_options(wire, packet)
    if needs_admission(packet):
        if empty:
            raise ValueError("Empty terminal cannot contain visible history")
        if set(replies) != {"IPE", "MLE"}:
            raise ValueError("Expected both independent rankings")
        choices = [writer_choice(task, wire, packet, replies[kind]) for kind in ("IPE", "MLE")]
        if all(action == "CLOSE" for action, _ in choices):
            if choices[0][1] != choices[1][1]:
                raise ValueError("The readouts disagree on how to close history")
            return "CLOSE", choices[0][1]
        return "KEEP", wire
    if replies:
        raise ValueError("Unexpected estimator call for ineligible input")
    if empty:
        return empty_contract, empty[empty_contract]
    return "KEEP", wire
