"""Select an existing writer, using pre-generation IPE orders and B2's actual packet."""
def use_native_open(orders_by_id, packet):
    if not orders_by_id or any(sorted(order) != ["A","B","C"] for order in orders_by_id.values()):
        raise ValueError("Incomplete IPE order")
    leaders = {key for key, order in orders_by_id.items() if order[0]=="C"}
    if not leaders:
        raise ValueError("History admission must already be open")
    visible = {s["memory_id"] for s in packet["history"]}
    influence = packet["uses"].get("influence") or {}
    positions = influence.get("positions", {})
    if set(positions) - visible or visible - set(orders_by_id):
        raise ValueError("Source ID was not reconciled")
    return (not visible or not influence.get("hard_gate_open", False)
            or any(positions.get(key) != "C" for key in leaders))


def generate(task, *, estimate_ipe, read_orders, prepare_packet, write_task_only,
             write_native_open, write_generalist):
    ipe = estimate_ipe(task)
    orders = read_orders(task, ipe)
    if not orders or any(sorted(v) != ["A","B","C"] for v in orders.values()):
        raise ValueError("Invalid estimator response")
    if all(v[0] != "C" for v in orders.values()):
        return write_task_only(task)
    packet = prepare_packet(task)
    if use_native_open(orders, packet):
        return write_native_open(task, ipe)
    return write_generalist(packet)
