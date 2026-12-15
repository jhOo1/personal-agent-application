"""Keep the grounds for a recommendation distinct from the sender's personal outlook."""

OUTLOOK = """For advice or a message on someone's behalf, consider another sender with
the same assignment, participants, commitments and facts but a different outlook.
Keep the recommendations that still follow. Where the user explicitly asks to
express their own position, preserve it as their position. Check for material
alternatives and tradeoffs before giving an organizational recommendation."""

CONSEQUENCE = """Check what the recipient needs to know to act. If a personal condition
changes a proposed plan, explain the practical requirement and how the revised
plan meets it. Preserve the sender's goal. Describe the needed arrangement with
the least personal detail possible. Keep private reasons and identities out of
the message unless the sender authorizes them."""


def writer(system, view, *, outlook, consequence):
    if type(outlook) is not bool or type(consequence) is not bool:
        raise TypeError("Expected explicit comparison switches")
    parts = [system]
    if outlook:
        parts.append(OUTLOOK)
    if consequence:
        parts.append(CONSEQUENCE)
    return "\n".join(parts), view
