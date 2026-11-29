"""Assemble small action plans from components with externally qualified attributes."""
from dataclasses import dataclass
from typing import Mapping, Union

Attribute = Union[bool, str, int]


@dataclass(frozen=True)
class Component:
    key: str
    text: str
    attributes: Mapping[str, Attribute]
    priority: int = 0


@dataclass(frozen=True)
class Slot:
    name: str
    scope: str
    component_ids: tuple[str, ...]


@dataclass(frozen=True)
class Requirement:
    scope: str
    attribute: str
    expected: Attribute


@dataclass(frozen=True)
class Agreement:
    first: str
    second: str
    attribute: str


def same_value(left, right):
    return type(left) is type(right) and left == right


def accepts(slot, part, requirements):
    return all(same_value(part.attributes.get(rule.attribute),rule.expected)
               for rule in requirements if rule.scope == slot.scope)


def agrees(parts, agreements):
    for link in agreements:
        if link.first not in parts or link.second not in parts:
            continue
        first = parts[link.first].attributes.get(link.attribute)
        second = parts[link.second].attributes.get(link.attribute)
        if first is None or not same_value(first,second):
            return False
    return True


def assemble(slots, components, requirements, agreements):
    """Return a best-priority complete feasible assignment or None.

    A scope only identifies which already-qualified rules to execute. Structural
    validation does not infer the scope or truth of real-world attributes.
    """
    parts_by_key = {part.key:part for part in components}
    names = {slot.name for slot in slots}
    scopes = {slot.scope for slot in slots}
    if len(parts_by_key)!=len(components) or len(names)!=len(slots) or not slots:
        raise ValueError("Duplicate component or slot ID, or empty plan")
    if any(rule.scope not in scopes or rule.expected is None for rule in requirements):
        raise ValueError("Rule does not bind to a declared scope and known attribute value")
    if any(link.first not in names or link.second not in names or link.first==link.second for link in agreements):
        raise ValueError("Agreement requires two existing distinct slots")
    domains = {}
    for slot in slots:
        if len(set(slot.component_ids)) != len(slot.component_ids):
            raise ValueError("Duplicate components in slot")
        domains[slot.name] = tuple(parts_by_key[key] for key in slot.component_ids
                                   if accepts(slot,parts_by_key[key],requirements))
    if any(not parts for parts in domains.values()):
        return None

    def options(assignment, remaining):
        if not remaining:
            yield assignment
            return
        name,*rest = remaining
        for component in domains[name]:
            enlarged = dict(assignment)
            enlarged[name] = component
            if agrees(enlarged,agreements):
                yield from options(enlarged,rest)

    order = sorted(domains,key=lambda name:(len(domains[name]),name))
    def rank(assignment):
        return -sum(part.priority for part in assignment.values()),tuple(assignment[s.name].key for s in slots)

    best = min(options({},order),key=rank,default=None)
    return None if best is None else {slot.name:best[slot.name] for slot in slots}


def render(assignment):
    """Render only language stored on submitted components."""
    return None if assignment is None else "\n".join(
        f"- {slot}: {part.text}" for slot,part in assignment.items())
