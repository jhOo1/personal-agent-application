"""One execution rule for QAMC's additional writing calls.

An inspection may return no operation, an operation without any personal field,
or one carrying only selected uses. Materialize the request from the permitted
uses, never from the inspection transcript. A restriction changes evidence
availability with the already made inspection and the draft held fixed.
"""
from dataclasses import dataclass, replace
import json

import assignment_controller as incumbent
from paired_jobs import wire
from qamc import draft_link, draft_judgment
from soft_recovery import retry_writer


@dataclass(frozen=True)
class Use:
    source: str
    target: int | str
    quote: str
    kind: str = ""
    purpose: str = ""


@dataclass(frozen=True)
class Action:
    path: str
    task: dict
    draft: str = ""
    uses: tuple[Use, ...] = ()
    outline: tuple = ()
    instruction: str = ""

    @property
    def sources(self):
        return frozenset(u.source for u in self.uses)

    def restrict(self, visible):
        """A second permission decision can only remove uses."""
        allowed = frozenset(visible)
        return replace(self, uses=tuple(u for u in self.uses if u.source in allowed))

    def withdraw(self, source, target):
        """Revoke one source at one decision. Preserve its other authorized uses."""
        return replace(self, uses=tuple(u for u in self.uses if (u.source, u.target) != (source, target)))

    def render(self):
        if self.path == "keep":
            return None
        if self.path == "check":
            if self.uses:
                raise ValueError("The judgment editor has no personal evidence slot")
            body = dict(assignment=self.task, draft=self.draft, focus=self.task["query"],
                        check=draft_judgment.basis.GENERAL)
            return wire(draft_judgment.EDIT, body, 8192)
        if self.path == "personal":
            if not self.uses:
                return None
            evidence = {u.source: u.quote for u in self.uses}
            return wire(draft_link.EDIT, dict(assignment=self.task, draft=self.draft, records=evidence), 8192)
        if self.path == "edit":
            # Re-derive the style prompt as well as its record fields.
            return incumbent.core.base.message(self.task, [dict(memory_id=u.source, text=u.quote)
                                                          for u in self.uses], self.draft)
        if self.path not in ("compile", "reconsider", "check_authority"):
            raise ValueError("Unknown action")
        if self.path == "reconsider" and not self.uses:
            return None
        decisions = []
        for i, kind, anchor in self.outline:
            selected = [dict(source=u.source, evidence=u.quote, kind=u.kind, use=u.purpose)
                        for u in self.uses if u.target == i]
            decisions.append(dict(index=i, kind=kind, anchor=anchor, evidence=selected))
        return wire(self.instruction, dict(assignment=self.task, decisions=decisions), 8192)


def authorize(path, request, task, records, draft=""):
    """Decode each frozen reader's accepted uses and validate before dispatch."""
    if request is None:
        return Action("keep", task, draft)
    catalog = draft_link.catalog(records)
    system, content = request["messages"]
    body = json.loads(content["content"])
    if path in ("compile", "reconsider", "check_authority"):
        decisions = body["decisions"]
        outline = tuple((d["index"], d["kind"], d["anchor"]) for d in decisions)
        if any(idx != j or not anchor or anchor not in task["query"]
               for j, (idx, _, anchor) in enumerate(outline)):
            raise ValueError("Unbound decision")
        uses = tuple(Use(e["source"], d["index"], e["evidence"], e["kind"], e["use"])
                     for d in decisions for e in d["evidence"])
        action = Action(path, task, uses=uses, outline=outline, instruction=system["content"])
    elif path == "edit":
        uses = tuple(Use(e["source"], "style", e["preference"]) for e in body["author_style"])
        action = Action(path, task, draft, uses)
    elif path == "personal":
        uses = tuple(Use(k, "restore", v) for k, v in body["records"].items())
        action = Action(path, task, draft, uses)
    elif path == "check":
        action = Action(path, task, draft)
    else:
        raise ValueError("No writer on this path")
    for u in action.uses:
        text = catalog.get(u.source)
        if not text or not u.quote.strip() or u.quote not in text:
            raise ValueError("Unknown or stale source")
        if path in ("personal", "edit") and text != u.quote:
            raise ValueError("Changed record")
    # Re-serialization also checks the task, draft, message roles and fixed templates.
    if action.render() != request:
        raise ValueError("Request contains fields outside its authorization")
    return action


def plan(client, key, task, records, state):
    spec = incumbent.plan(client, key, task, records, state)
    return spec, authorize(spec.action, spec.writer, task, records, state.draft)


def review(client, key, spec, records, draft):
    step = incumbent.review(client, key, spec, records, draft)
    return step, authorize(step.path, step.editor, spec.view["assignment"], records, draft)


def execute(client, key, action, fallback):
    request = action.render()
    text = fallback if request is None else retry_writer(client, key, "Write-exclusion", request)
    if not text.strip():
        raise ValueError("Missing delivery")
    return text


def answer(client, key, task, records, state):
    spec, initial = plan(client, key, task, records, state)
    draft = execute(client, "compose/" + key, initial, state.draft)
    if spec.view is None:
        return draft
    _, revision = review(client, key, spec, records, draft)
    return execute(client, "revision/" + key, revision, draft)
