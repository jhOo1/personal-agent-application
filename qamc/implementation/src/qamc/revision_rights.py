"""Limit authority to a use, even when several changes were proposed together."""
from qamc import revision_scope as scope

permission = scope.permission
review = scope.draft_link

LIMIT = """The quoted constraints can rule out a proposal. Satisfy them through the
choice of action. Keep the reason private and do not describe the affected person's
history to explain an exclusion. Keep the draft if its actions already fit."""


def binding_spans(view):
    found = {}
    for d in view["decisions"]:
        for edge in d["evidence"]:
            if edge["kind"]=="constraint":
                quote = edge["evidence"]
                if not isinstance(quote,str) or not quote.strip():
                    raise ValueError("Missing binding phrase")
                parts = found.setdefault(edge["source"],[])
                if quote not in parts:
                    parts.append(quote)
    return found


def filter_links(view,links):
    visible = permission.visible(view)
    binding = binding_spans(view)
    ranked,limits = [],[]
    for quote,op,ids in links or []:
        if op=="limit":
            kept = [s for s in ids if s in binding]
            if kept and [quote,op,kept] not in limits:
                limits.append([quote,op,kept])
                ranked.append([quote,op,kept])
        elif op in review.OPERATIONS and set(ids)-visible:
            ranked.append([quote,op,ids])
    return ranked,limits


def project(view,records,draft,links,witness,arm):
    """A missing record can fill a gap. An already accepted limit can veto an action."""
    if arm not in ("bundle","local","separate"):
        raise ValueError("Unknown operation policy")
    info = scope.audit(view,links)
    if not scope.authorize(info,permission.agreement(links,witness)):
        return None
    if arm=="bundle":
        return review.project(view,records,draft,links,"linked")
    ranked,veto = filter_links(view,links)
    if not permission.permitted(view,ranked,witness):
        return None
    if arm=="local" or not veto:
        return review.project(view,records,draft,ranked,"linked")
    # A veto takes priority. An editor enforcing it receives no other proposals.
    prompt,data = review.project(view,records,draft,veto,"linked")
    spans = binding_spans(view)
    if not all(q in text for k,text in data["records"].items() for q in spans[k]):
        raise ValueError("The original restriction is no longer present")
    data["records"] = {k:spans[k] for k in data["records"]}
    return prompt+"\n"+LIMIT,data
