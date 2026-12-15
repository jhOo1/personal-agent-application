"""Separate the permission to suggest an option from permission to rank by taste."""
from qamc.proposal_use import targets
from qamc.source_exception import sources, retain

OPTION = ("may inspire an optional idea that serves this task on its own merits. "
          "Keep alternatives and avoid using this taste to justify a ranking")


def project(view, order, mode):
    """Never touch a record with any constraint or situational use."""
    if mode not in ("repeat", "first", "priority"):
        raise ValueError("Unknown rule")
    eligible = targets(view)[0]
    if mode == "repeat" or not eligible or order is None:
        return view
    if not eligible <= set(order) or any(not isinstance(v, str) or sorted(v) != list("ABC")
                                         for v in order.values()):
        raise ValueError("Expected one complete order per source")
    hidden = {k for k in eligible if order[k][0] == "A"}
    result = retain(view, sources(view) - hidden)
    if mode == "first":
        return result
    # B > A > C makes non-use more plausible than a decisive preference.
    optional = {k for k in eligible if order[k] == "BAC"}
    return dict(result, decisions=[
        dict(d, evidence=[dict(e, use=OPTION) if e["source"] in optional else e
                          for e in d["evidence"]])
        for d in result["decisions"]
    ])
