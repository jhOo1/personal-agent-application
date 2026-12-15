"""Select one permissible revision from the assignment and its draft.

The caller supplies the frozen plan and reader proposals. A reviewer can return
a set of grounded corrections for an owned decision, or authorize a check of
public evidence. Only the first path can carry personal facts to the editor.
"""
from qamc import draft_judgment as judgment
from qamc import draft_link, participant_review, revision_boundary


def route(view, records, proposals, concern):
    if draft_link.eligible(view, records, proposals):
        return "personal"
    if not concern or not judgment.basis.eligible(view, records):
        return "keep"
    if not any(m["memory_id"]==concern.get("source") for m in records):
        return "keep"
    judgment.basis.grounded(view["assignment"], records, concern)
    return "check" if concern["test"] in judgment.TOPICS else "keep"


def review(view, records, draft, proposals, concern, *, private=True):
    choice = route(view, records, proposals, concern)
    if choice=="personal":
        return choice,participant_review.inquiry(view,records,draft,"participant")
    if choice=="check":
        return choice,judgment.review(view,records,draft,concern,private)
    return choice,None


def edit(view, records, draft, proposals, concern, *, corrections=None, witness=None,
         authorized=False, focused=True):
    """Return at most one writer input and never send a reviewer's raw reply."""
    choice = route(view,records,proposals,concern)
    if choice=="personal":
        return revision_boundary.project(view,records,draft,corrections,witness)
    if choice!="check" or authorized is not True:
        return None
    prompt,data = judgment.project(view,records,draft,concern,True)
    if not focused:
        data = dict(data,focus=view["assignment"]["query"],check=judgment.basis.GENERAL)
    return prompt,data
