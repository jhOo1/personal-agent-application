"""Request a second independent ranking only if the first ranking would close history."""
import json
from admission import eligible, estimator_wire, writer_choice
from empty_delivery import ARMS, writer_options


def next_writer(task, wire, packet, request_ranking, empty_contract):
    if empty_contract not in ARMS or json.loads(wire["messages"][1]["content"]) != packet:
        raise ValueError("Unrecognized writer or packet mismatch")
    if not eligible(packet):
        options = writer_options(wire,packet)
        return (empty_contract,options[empty_contract]) if options else ("KEEP",wire)
    for kind in ("IPE","MLE"):
        response = request_ranking(kind,estimator_wire(task,kind))
        if not response or response["status"] != "OK":
            return "MISSING",None
        try:
            action, target = writer_choice(task,wire,packet,response["answer"])
        except (ValueError,TypeError,KeyError):
            return "MISSING",None
        if action == "KEEP":
            return action,target
    return action,target
