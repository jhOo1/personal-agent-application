"""Select grounded generation only after two readers support the same source."""
def recover_support(orders, grounded_ids):
    if not orders or any(order[0] == "C" for order in orders.values()):
        return False
    return any(orders[mid][0] == "B" for mid in grounded_ids if mid in orders)
