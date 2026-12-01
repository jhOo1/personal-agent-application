"""Route a fixed candidate set before requesting an answer. Services are injected by the caller."""
from pathlib import Path
from runpy import run_path

history_on = run_path(str(Path(__file__).resolve().parents[1]/"ipe_lazy_execution_v1/policy.py"))["history_on"]


def generate(task, *, estimate_ipe, read_orders, prepare_routed_packet, write_task_only,
             write_generalist, write_native_open, recover_empty=True):
    """Use the existing IPE and B2 service contracts and generate exactly one endpoint.

    read_orders validates the estimator result against the ordered task candidate IDs.
    write_native_open accepts the already generated IPE result for reuse in native RP.
    Estimator/parsing/service failures propagate to the caller's ledger.
    """
    ipe = estimate_ipe(task)
    if not history_on(read_orders(task, ipe)):
        return write_task_only(task)
    packet = prepare_routed_packet(task)
    if not isinstance(packet["history"], list):
        raise ValueError("The B2 packet must contain the actual ordered source list")
    if recover_empty and not packet["history"]:
        return write_native_open(task, ipe)
    return write_generalist(packet)
