"""Expose and resolve provenance for typed slots using only visible tool observations."""
from collections import defaultdict
import json
import re


LABEL_FIELDS = {"title", "name", "label", "type", "artist", "city", "country", "entitytype"}
IDENTIFIER = re.compile(r"(?i)(?:^|_)(?:id|code)$|(?:Id|ID|Code)$")
SAFE_TEXT = re.compile(r"[A-Za-z0-9\-_.:]{2,96}")


def normalized(key):
    return re.sub(r"[^a-z0-9]", "", key.casefold())


def fields(tools):
    accepted = {}
    for item in tools:
        function = item["function"]
        for key, schema in function["parameters"].get("properties", {}).items():
            if (IDENTIFIER.search(key) and normalized(key) not in {"statuscode", "httpcode", "requestid"}
                    and schema.get("type") in {"string", "integer"}):
                accepted[function["name"], key] = schema
    return accepted


def valid(value, schema):
    kind = schema.get("type")
    scalar = (kind == "string" and isinstance(value, str) and SAFE_TEXT.fullmatch(value)
              or kind == "integer" and type(value) is int)
    return bool(scalar and ("enum" not in schema or any(
        type(item) is type(value) and item == value for item in schema["enum"])))


def observations(messages):
    pending = set()
    for index, message in enumerate(messages):
        if message["role"] == "assistant":
            pending = {item["id"] for item in message.get("tool_calls") or [] if item.get("id")}
        elif message["role"] != "tool":
            pending.clear()
        call_id = message.get("tool_call_id")
        if message["role"] != "tool" or call_id not in pending:
            continue
        pending.remove(call_id)
        try:
            decoded = json.loads(message["content"])
        except (ValueError, TypeError):
            continue
        if not isinstance(decoded, dict) or decoded.get("status_code") not in (0, 200, "200"):
            continue
        if "response" in decoded:
            yield index, decoded["response"]


def entries(node, path=()):
    if isinstance(node, list):
        for i, value in enumerate(node):
            yield from entries(value, (*path, i))
    if isinstance(node, dict):
        labels = {k: v[:120] for k, v in node.items()
                  if normalized(k) in LABEL_FIELDS and isinstance(v, str)}
        for key, value in node.items():
            target = (*path, key)
            if IDENTIFIER.search(key):
                yield target, value, labels
            yield from entries(value, target)


def source_tokens(path, labels):
    names = [str(p).casefold() for p in path if isinstance(p, str)]
    names.extend(v.casefold() for k, v in labels.items() if normalized(k) in {"type", "entitytype"})
    return {normalized(w) for n in names for w in re.split(r"[_\-/ ]", n) if w}


def matches(slot, path, labels):
    kind = re.sub(r"(?:id|code)$", "", normalized(slot))
    leaf = normalized(path[-1])
    if leaf == normalized(slot):
        return True
    known = source_tokens(path[:-1], labels)
    return leaf in {"id", "code"} and kind and bool({kind, kind + "s", kind + "es"} & known)


def table(messages, tools, limit=16):
    slots = fields(tools)
    refs = defaultdict(dict)
    for index, observed in observations(messages):
        for path, value, labels in entries(observed):
            for (tool, slot), schema in slots.items():
                if matches(slot, path, labels) and valid(value, schema):
                    # Removing duplicate values keeps the most recent provenance.
                    refs[tool, slot].pop(value, None)
                    refs[tool, slot][value] = {"message_index": index, "path": list(path), "value": value,
                                               "observed_labels": labels}
    return {pair: {f"E{i + 1}": row for i, row in enumerate(tuple(values.values())[-limit:])}
            for pair, values in refs.items()}


def resolve(values, source_info, schema):
    """A reference resolves only in the candidates offered for this one tool field."""
    if set(values) != {"literal", "reference"} or not isinstance(values["reference"], str):
        raise ValueError("invalid paired argument")
    if not valid(values["literal"], schema):
        raise ValueError("literal is incompatible with parameter schema")
    reference = values["reference"]
    if reference not in source_info:
        return {"literal": values["literal"], "bound": None}
    resolved = source_info[reference]["value"]
    if not valid(resolved, schema):
        raise ValueError("bound value is incompatible with parameter schema")
    return {"literal": values["literal"], "bound": resolved}
