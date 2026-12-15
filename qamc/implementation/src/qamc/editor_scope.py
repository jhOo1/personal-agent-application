"""Pass only the evidence needed by the selected QAMC revision.

The reviewer can use linked passages and personal beliefs to decide to act.
Its claims and the private belief are never appended to the editorial request.
"""
from qamc import draft_link, repair_router


def edit(view, records, draft, proposals, concern, *, corrections=None,
         witness=None, authorized=False):
    """Keep the established permissions. Drop passage directions and the private focus."""
    approved = repair_router.edit(view, records, draft, proposals, concern,
                                  corrections=corrections, witness=witness,
                                  authorized=authorized, focused=False)
    if approved is None:
        return None
    _, packet = approved
    if "records" in packet:
        if set(packet) != {"assignment", "draft", "records", "links"}:
            raise ValueError("Unexpected personal review fields")
        return draft_link.EDIT, {k: packet[k] for k in ("assignment", "draft", "records")}
    if set(packet) != {"assignment", "draft", "focus", "check"}:
        raise ValueError("Unexpected public review fields")
    return approved
