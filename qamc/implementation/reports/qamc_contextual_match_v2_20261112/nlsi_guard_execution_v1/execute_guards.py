"""Evaluate compiled standing-instruction guards over explicit call state."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Field:
    action: str
    argument: str = ""  # Empty argument represents the presence of an action.


@dataclass(frozen=True)
class Guard:
    field: Field
    value: str | None = None  # None requires an existing action/argument only.


@dataclass(frozen=True)
class Effect:
    field: Field
    values: tuple[str, ...] = ()
    copy_from: Field | None = None


@dataclass(frozen=True)
class Rule:
    source_id: str
    guards: tuple[Guard, ...]
    effect: Effect


def matches(guard, state):
    values = state.get(guard.field)
    if values is None or values == ("?",):
        return False
    if guard.value is None:
        return True
    # A guard on one choice cannot assign the same effect to the other choices.
    return bool(values) and all(value.casefold() == guard.value.casefold() for value in values)


def proposal(rule, state):
    effect = rule.effect
    if not all(matches(guard, state) for guard in rule.guards):
        return None
    target_called = Field(effect.field.action) in state
    if effect.field.argument and not target_called:
        return None
    if effect.copy_from is not None:
        copied = state.get(effect.copy_from)
        return copied if copied != ("?",) else None
    return tuple(dict.fromkeys(effect.values))


def guard_key(guards):
    return frozenset((g.field, g.value.casefold() if g.value is not None else None) for g in guards)


def entailed_guards(guards):
    return guards | {(field, None) for field, _ in guards} | {
        (Field(field.action), None) for field, _ in guards}


def stronger(left, right):
    """Test logical containment for conjunctions of exact or existence guards."""
    stronger_guards, weaker_guards = guard_key(left.guards), guard_key(right.guards)
    implied, reciprocal = entailed_guards(stronger_guards), entailed_guards(weaker_guards)
    return weaker_guards <= implied and not stronger_guards <= reciprocal


def resolve_round(explicit, rules, previous, choices, completed):
    proposals = defaultdict(list)
    for rule in rules:
        field = rule.effect.field
        if (field in explicit and explicit[field] != ("?",)) or field.action in completed:
            continue
        value = proposal(rule, previous)
        if value is not None:
            proposals[rule.effect.field].append((rule, value))
    state = dict(explicit)
    traces, conflicts = {}, {}
    for field, rows in proposals.items():
        maximal = [(rule, value) for rule, value in rows
                   if not any(stronger(other, rule) for other, _ in rows)]
        values = {frozenset(v.casefold() for v in value) for _, value in maximal}
        sources = sorted({rule.source_id for rule, _ in maximal})
        if len(values) == 1:
            value = min(value for _, value in maximal)
            if field in choices:
                value = tuple(v for v in value if v.casefold() == choices[field].casefold())
                if not value:
                    continue
            state[field] = value
            traces[field] = sources
        else:
            conflicts[field] = sources
    return state, traces, conflicts


def fingerprint(state):
    return tuple(sorted((field.action, field.argument, values) for field, values in state.items()))


def execute(explicit, rules, rounds=None, choices=None, completed=()):
    """Recompute from the explicit seed each round so invalidated effects retract."""
    choices = choices or {}
    explicit = {field: (choices[field],) if field in choices else value
                for field, value in explicit.items()}
    completed = frozenset(completed) - {field.action for field in explicit if not field.argument}
    state = dict(explicit)
    seen = {fingerprint(state)}
    steps = len(rules) + 2 if rounds is None else rounds
    trace, conflicts = {}, {}
    for step in range(steps):
        updated, trace, conflicts = resolve_round(explicit, rules, state, choices, completed)
        if updated == state:
            return {"status": "STABLE", "state": state, "sources": trace,
                    "conflicts": conflicts, "rounds": step + 1}
        key = fingerprint(updated)
        if key in seen:
            return {"status": "UNSTABLE", "state": dict(explicit), "sources": {},
                    "conflicts": conflicts, "rounds": step + 1}
        seen.add(key)
        state = updated
    if rounds is not None:
        return {"status": "PARTIAL", "state": state, "sources": trace,
                "conflicts": conflicts, "rounds": steps}
    return {"status": "UNSTABLE", "state": dict(explicit), "sources": {},
            "conflicts": conflicts, "rounds": steps}


def calls(state):
    """Render schema-level output records. The schema validation is upstream."""
    result = []
    actions = sorted(field.action for field in state if not field.argument)
    for action in actions:
        slots = sorted((field.argument, value) for field, value in state.items()
                       if field.action == action and field.argument)
        if sum(len(values) > 1 for _, values in slots) > 1:
            raise ValueError("Two independent alternative arguments require explicit pairing")
        variants = product(*(value for _, value in slots))
        for variant in variants:
            result.append({"action": action, "arguments": dict(zip((k for k, _ in slots), variant))})
    return result


def execute_branches(explicit, rules, completed=(), rounds=None):
    root = execute(explicit, rules, rounds=rounds, completed=completed)
    alternatives = [(field, values) for field, values in root["state"].items() if len(values) > 1]
    if len(alternatives) > 1:
        raise ValueError("Multiple alternative arguments require explicit pairing")
    if alternatives:
        field, values = alternatives[0]
        branches = [execute(explicit, rules, rounds=rounds, choices={field: value},
                            completed=completed) for value in values]
        if any(b["state"].get(field) != (value,) for value, b in zip(values, branches)):
            raise ValueError("A branch invalidated its own supporting alternative")
        if any(any(len(items) > 1 for items in b["state"].values()) for b in branches):
            raise ValueError("Nested alternatives require an explicitly coupled branch representation")
    else:
        branches = [root]
    rendered = []
    for branch in branches:
        for call in calls(branch["state"]):
            if call not in rendered:
                rendered.append(call)
    return rendered, branches
