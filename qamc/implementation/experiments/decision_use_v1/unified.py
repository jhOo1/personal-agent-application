"""Build one candidate writer request from the commission, history and v4.1 state.

No grade, benchmark tag, reference answer or prior outcome enters dispatch. The
caller's opaque key is used for reader receipts only. None preserves the delivery.
"""
from dataclasses import dataclass
import json

import independent_run as checks
# The frozen implementation also ships an unrelated letter_joint.py.
from experiments.decision_use_v1 import letter_joint as letters
from paired_jobs import wire, b, validated, encode, base
from routing_check import route, uses_specialist, correspondence
from qamc import preference_priority, letter_perspective


@dataclass(frozen=True)
class Incumbent:
    # Only the correspondence editor reads the draft.
    draft: str = ""
    action: str = ""
    order: str | None = None


def branch(task, records):
    if not records:
        return "keep"
    path = route(task)
    if path == "correspondence":
        return "edit"
    if path != "advice" or correspondence(task["query"]):
        return "keep"
    if uses_specialist(task):
        return "reconsider" if len(records) == 1 else "keep"
    return "compile"


def message(task, records, draft, perspective=None):
    """Attach compatible author instructions once. The default enables brevity alone."""
    cues = letters.lp.author_cues(records)
    if perspective is not None and letter_perspective.directions(records):
        if cues:
            raise ValueError("Conflicting edits require a separate comparison")
        return letter_perspective.request(task, draft, records, perspective, b.fill.SOURCE)
    if not cues:
        return None
    if not draft.strip():
        raise ValueError("An edit needs the original delivery")
    brief = letters.lp.editor_wire(task["query"], draft, cues, "brief")
    system, body = brief["messages"]
    data = json.loads(body["content"])
    bound = {key for key,_ in cues}
    others = [dict(source=m["memory_id"], preference=m["text"]) for m in records
              if m["memory_id"] not in bound and letters.FORM.search(m["text"])]
    if not others:
        return brief
    data["author_style"].extend(others)
    return dict(brief, messages=base.messages(system["content"] + "\n" + letters.PRESERVE, data))


def resolve(client, task, items):
    """Ask only the selected context reader. Recover a missing outer array once."""
    strict = checks.parent.strict
    prefix = strict.NAME + "/resolve"
    request = wire(*strict.policy.inquiry(task, items, "resolve"), 4096)
    received = []

    def parse(text):
        received.append(text)
        return strict.policy.parse(task, items, text)

    try:
        return validated(client, prefix, "Referent", request, parse)
    except ValueError as exc:
        if str(exc) != "Invalid Referent after 3 attempts":
            raise
    for text in received:
        try:
            return checks.parent.recover(task, items, text)
        except (ValueError, KeyError, TypeError):
            continue
    return []


def general(client, key, task, records):
    """Scope optional evidence, then authorize a stance or resolve a missing referent."""
    control = checks.target_run
    rules = checks.parent.strict.policy
    local = checks.LocalReferences(client, key)
    _, active = checks.compile_packet(local, key, task, records)
    _, packet, _ = checks.authority.candidate.compile_policy(client, key, task, records)
    prompt, view = checks.authority.candidate.action.writer(packet, "use")
    if control.policy.target(view, active) != "unchanged":
        inquiry = wire(*control.scope.inquiry(task, "direct"), 4096)
        flags = validated(client, control.NAME + "/direct", "Mandate", inquiry, control.scope.parse)
        prompt, view = control.policy.compile_input(prompt, view, active, flags)
    if not active:
        scoped = encode(local, key, task, records)[3]["scoped"]
        items = rules.candidates(scoped, active)
        if items:
            keep = resolve(client, task, items)
            prompt, view = rules.project(prompt, view, scoped, active, keep)
    return prompt, view


def request(client, key, task, records, state, *, check=None, perspective=None):
    """Compile at most one writer call. The experimental switches default to off."""
    if check not in (None, "general", "local") or perspective not in (None, "general", "local"):
        raise ValueError("Unknown comparison")
    path = branch(task, records)
    if path == "keep":
        return None
    if path == "edit":
        return message(task, records, state.draft, perspective)
    if path == "reconsider":
        def read():
            return checks.authority.candidate.compile_policy(client, key, task, records)[1]
        packet = preference_priority.replacement(state.action, state.order, records, read)
        if packet is None:
            return None
        prompt, view = checks.authority.candidate.action.writer(packet, "use")
    else:
        prompt, view = general(client, key, task, records)
        if check is not None and checks.guard.eligible(view, records):
            token = b.fill.sha([task, records])[:24]
            link = checks.assess(client, token, task, records)["link"]
            prompt, view = checks.guard.project(prompt, view, records, link, check)
    return wire(prompt, view, 8192)
