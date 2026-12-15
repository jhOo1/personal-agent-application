"""Compose QAMC advice, correspondence and revision from an assignment.

Records and the request alone choose the action. Keys address cached calls.
The caller supplies the incumbent draft for edits and the reader order when
the initial policy has deferred a single preference.
"""
from dataclasses import dataclass
import json

import decision_policy as core
from paired_jobs import ask, b, encode, wire
from qamc import draft_bundle, draft_link, editor_scope, personal_links
from qamc import repair_router as router
from soft_recovery import retry_writer

Incumbent = core.Incumbent
checks = core.base.checks


@dataclass(frozen=True)
class Plan:
    action: str
    writer: dict | None
    view: dict | None = None
    proposals: tuple = ()


@dataclass(frozen=True)
class Revision:
    path: str
    editor: dict | None = None
    specific: dict | None = None
    invalid: bool = False


class Memo:
    """Reuse the original reader proposals for the optional draft review."""
    def __init__(self, client):
        self.client = client
        self.answers = {}

    def ask(self, slot, stage, request):
        if stage not in ("Plan", "Link"):
            return self.client.ask(slot, stage, request)
        key = slot, stage, b.fill.sha(request)
        if key not in self.answers:
            self.answers[key] = self.client.ask(slot, stage, request)
        return self.answers[key]


def plan(client, key, task, records, incumbent):
    action = core.action(task, records)
    cached = Memo(client)
    writer = core.request(cached, key, task, records, incumbent)
    if action != "compile":
        return Plan(action, writer)
    view = json.loads(writer["messages"][1]["content"])
    if view["assignment"] != task:
        raise ValueError("Mismatched task")
    proposals = ()
    if personal_links.candidate(view, records):
        reader = checks.LocalReferences(cached, key)
        proposals = tuple(encode(reader, key, task, records)[1])
    return Plan(action, writer, view, proposals)


def needs_belief_check(spec, records):
    return (spec.view is not None and not draft_link.eligible(spec.view, records, spec.proposals)
            and checks.guard.eligible(spec.view, records))


def review(client, key, spec, records, draft):
    """Return two matched editor requests for comparison. At most one executes."""
    if spec.view is None:
        return Revision("keep")
    view = spec.view
    link = None
    if needs_belief_check(spec, records):
        token = b.fill.sha([view["assignment"], records])[:24]
        signal = checks.assess(client, token, view["assignment"], records)
        if signal["invalid"]:
            return Revision("keep", invalid=True)
        link = signal["link"]
    case = view, records, draft, spec.proposals, link
    choice, inquiry = router.review(*case)
    if not inquiry:
        return Revision("keep")
    prompt, body = inquiry
    if choice == "personal":
        slot = "bound-review-1/" + key
        raw = ask(client, slot + "/participant", "Review", wire(prompt, body, 4096))
        try:
            links = draft_bundle.parse(body, raw)
        except (KeyError, TypeError, ValueError):
            return Revision(choice, invalid=True)
        info = router.revision_boundary.scope.audit(view, links)
        witness = None
        if info["closed"] and info["missing"]:
            evidence = personal_links.inquiry(view, records, "linked")
            raw = ask(client, slot + "/witness", "Review", wire(*evidence, 4096))
            try:
                witness = personal_links.parse(evidence[1], raw)
            except (KeyError, TypeError, ValueError):
                return Revision(choice, invalid=True)
        args = dict(corrections=links, witness=witness)
    else:
        slot = "draft-judgment-1-" + link["test"] + "/" + key
        raw = ask(client, slot + "/read", "Review", wire(prompt, body, 4096))
        try:
            ok = router.judgment.locate(draft, raw)
        except (TypeError, ValueError):
            return Revision(choice, invalid=True)
        args = dict(authorized=ok)
    general = editor_scope.edit(*case, **args)
    if not general:
        return Revision(choice)
    specific = router.edit(*case, **args)
    if not specific:
        raise ValueError("Editors disagree on permission")
    return Revision(choice, wire(*general, 8192), wire(*specific, 8192))


def answer(client, key, task, records, incumbent, *, mode):
    """Use mode 'base', 'simple' or 'specific'. No evaluation labels enter the call."""
    if mode not in ("base", "simple", "specific"):
        raise ValueError("Unknown revision policy")
    spec = plan(client, key, task, records, incumbent)
    if spec.writer is None:
        if not incumbent.draft.strip():
            raise ValueError("An incumbent response is required for a fallback")
        return incumbent.draft
    draft = retry_writer(client, "compose/" + key, "Write-exclusion", spec.writer)
    if not draft.strip():
        raise ValueError("Missing draft")
    if mode == "base" or spec.view is None:
        return draft
    step = review(client, key, spec, records, draft)
    req = step.editor if mode == "simple" else step.specific
    if req is None:
        return draft
    text = retry_writer(client, "revision/" + key, "Write-exclusion", req)
    if not text.strip():
        raise ValueError("Missing revision")
    return text
