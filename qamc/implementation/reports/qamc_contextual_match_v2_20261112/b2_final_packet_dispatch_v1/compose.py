"""Compile a single B2 final request from the actual result of admission."""
import json

from admission import writer_choice
from empty_delivery import ARMS as EMPTY_WRITERS, writer_options


def compose_writer(task, original_wire, original_packet, rank_response, *, check_admission, empty_writer):
    """Use one admission result and one final writer. Apply original render permissions afterwards."""
    if empty_writer not in (*EMPTY_WRITERS, "GENERAL_ONE"):
        raise ValueError("Unknown terminal contract")
    if check_admission:
        action, wire = writer_choice(task, original_wire, original_packet, rank_response)
    else:
        if rank_response is not None:
            raise ValueError("Unused admission response")
        if json.loads(original_wire["messages"][1]["content"]) != original_packet:
            raise ValueError("Mismatched parent writer and packet")
        action, wire = "KEEP", original_wire
    if empty_writer == "GENERAL_ONE":
        return action, "GENERAL_ONE", wire
    actual_packet = json.loads(wire["messages"][1]["content"])
    options = writer_options(wire, actual_packet)
    if not options:
        return action, "GENERAL_ONE", wire
    return action, empty_writer, options[empty_writer]
