"""Validate a model-compiled task and its unactivated standing instructions."""
import re

from execute_guards import Effect, Field, Guard, Rule


def action_schema(published_prompt):
    block = published_prompt.split("Schema:\n", 1)[1].split("\n\n", 1)[0]
    rows = (row.split(":", 1) for row in block.splitlines())
    schema = {"Get" + action.strip(): frozenset(slot.strip() for slot in slots.split(","))
              for action, slots in rows}
    if len(schema) != 17 or any(not allowed or "" in allowed for allowed in schema.values()):
        raise ValueError("Expected the 17 published NLSI functions")
    return schema


def string(value):
    if not isinstance(value, str) or not value.strip() or any(c in value for c in "\n\r"):
        raise ValueError("Expected a nonempty inline value")
    return value


def field(raw, schema):
    name, scope = raw["action"], raw["slot"]
    if name not in schema or (scope and scope not in schema[name]):
        raise ValueError("Field outside the published function schema")
    return Field(name, scope)


def values(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 3:
        raise ValueError("Expected one to three explicitly enumerated values")
    return tuple(dict.fromkeys(string(item) for item in raw))


def quote(quoted, source):
    if string(quoted) not in source:
        raise ValueError("Evidence is not an exact substring")


def compile_result(obj, payload, schema):
    if set(obj) != {"seed", "completed", "rules", "unresolved_sources"}:
        raise ValueError("Expected seed and a rule inventory")
    memories = {r["id"]: r["text"] for r in payload["history"]}
    explicit, rules, known = {}, [], set()
    for row in obj["seed"]:
        if set(row) != {"action", "arguments", "quote"}:
            raise ValueError("Unknown seed fields")
        quote(row["quote"], payload["dialogue"])
        presence = field({"action": row["action"], "slot": ""}, schema)
        if presence in explicit:
            raise ValueError("Represent parallel same-function requests with explicit alternatives")
        explicit[presence] = ()
        for slot, val in row["arguments"].items():
            explicit[field({"action": row["action"], "slot": slot}, schema)] = values(val)
    if not explicit:
        raise ValueError("At least one explicit task action is required")
    completed = obj["completed"]
    if not isinstance(completed, list) or any(name not in schema for name in completed):
        raise ValueError("Completed actions must use declared function names")
    for row in obj["rules"]:
        if set(row) != {"source", "quote", "if", "then"} or not row["then"]:
            raise ValueError("Unknown or incomplete rule")
        source = row["source"]
        quote(row["quote"], memories[source])
        known.add(source)
        guards = []
        for raw in row["if"]:
            if set(raw) != {"action", "slot", "equals"}:
                raise ValueError("Unknown guard fields")
            ref = field(raw, schema)
            match = None if raw["equals"] is None else string(raw["equals"])
            if match is not None and not ref.argument:
                raise ValueError("Action guards test presence only")
            guards.append(Guard(ref, match))
        for raw in row["then"]:
            ref = field(raw, schema)
            if set(raw) == {"action", "slot"} and not ref.argument:
                effect = Effect(ref)
            elif set(raw) == {"action", "slot", "values"} and ref.argument:
                effect = Effect(ref, values(raw["values"]))
            elif set(raw) == {"action", "slot", "copy"} and ref.argument:
                copied = field(raw["copy"], schema)
                if not copied.argument:
                    raise ValueError("Copy requires an existing argument")
                effect = Effect(ref, copy_from=copied)
            else:
                raise ValueError("Unknown effect fields")
            rules.append(Rule(source, tuple(guards), effect))
    unresolved = obj["unresolved_sources"]
    if (not isinstance(unresolved, list) or any(not isinstance(x, str) for x in unresolved)
            or (known | set(unresolved)) != memories.keys() or known & set(unresolved)):
        raise ValueError("Every history must be compiled or explicitly unresolved")
    return explicit, rules, completed


def final_strings(calls):
    def assignment(key, value):
        # The upstream NLSI scorer parses quoted values and has no escaped quote grammar.
        if re.search(r'["\\]', value):
            raise ValueError("Cannot express a value literally in the NLSI wire grammar")
        return f'{key}="{value}"'

    return [f"{call['action']}({', '.join(assignment(k, v) for k, v in call['arguments'].items())})"
            for call in calls]
