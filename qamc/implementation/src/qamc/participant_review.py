"""Check who benefits from a decision before proposing a correction."""
from qamc import revision_rights as rights

SCOPE = """
For each proposed correction identify who would carry out the action, who
would experience its consequences, and who would read the resulting text.
Consider replacing the organizer with another equally capable person while
leaving the beneficiary and the request unchanged. If the choice should
stay the same, omit the organizer's personal details from its justification.
If the organizer will participate, include constraints that affect taking
part. Preserve needs that must be met together and events that identify
the actual person or occasion. A private reason for avoiding an action
does not by itself supply content for somebody else's story or advice.
Apply this check silently and use exactly the requested output format."""


def inquiry(view, records, draft, reader):
    if reader not in ("ordinary", "participant"):
        raise ValueError("Unknown reader")
    prompt, data = rights.review.inquiry(view,records,draft)
    return (prompt+SCOPE if reader=="participant" else prompt),data


def decision(view, links, witness):
    info = rights.scope.audit(view,links)
    common = rights.permission.agreement(links,witness) if info["closed"] and info["missing"] else 0
    info.update(overlap=common,valid=links is not None,edit=rights.scope.authorize(info,common))
    return info


def project(view, records, draft, links, witness, priority):
    info = decision(view,links,witness)
    if not info["edit"]:
        return None
    # A restriction on an existing option takes precedence over new personal content.
    if priority and info["missing"] and info["unmet"]:
        return rights.project(view,records,draft,links,witness,"separate")
    return rights.review.project(view,records,draft,links,"linked")
