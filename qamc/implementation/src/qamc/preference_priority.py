"""Revisit a withheld record only if both forms of use outrank abstention."""
from qamc import source_exception

IGNORE = "A"
SUPPORT = "B"
DRIVE = "C"


def should_read(action, order, size, mode="both"):
    """Use only the incumbent's ranking and the public number of records."""
    if mode not in ("both", "first", "all"):
        raise ValueError("Unknown priority rule")
    if size != 1 or not source_exception.denied(action):
        return False
    if order is not None and (not isinstance(order, str) or sorted(order) != [IGNORE, SUPPORT, DRIVE]):
        raise ValueError("Invalid existing order")
    if mode == "all":
        return True
    if not order or order[0] != SUPPORT:
        return False
    return mode == "first" or order[-1] == IGNORE


def replacement(action, order, history, read, mode="both"):
    """Do not read or rewrite an already accepted or ineligible profile."""
    if not should_read(action, order, len(history), mode):
        return None
    packet = read()
    if not source_exception.sources(packet) <= {history[0]["memory_id"]}:
        raise ValueError("Record absent from supplied history")
    return source_exception.alternatives(action, packet, history).get("one_record")
