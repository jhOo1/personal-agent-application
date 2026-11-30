"""Bind native tool identifier arguments to observed structured values."""

from copy import deepcopy
from dataclasses import dataclass
import json
import re

IDENTIFIER = re.compile(r"(^|[_-])(id|url|uri|uuid)$|(?:ID|Id|URL|Url|URI|Uri|Uuid)$")
TYPES = {"integer": int, "string": str}


@dataclass(frozen=True)
class Reference:
    call_id: str
    path: tuple
    value: str | int


def decoded(text):
    for _ in range(2):
        if not isinstance(text, str):
            break
        try:
            text = json.loads(text)
        except ValueError:
            return None
    return text


def walk(value, path=()):
    if isinstance(value, dict):
        for key, item in value.items():
            if IDENTIFIER.search(key) and (type(item) is int or isinstance(item, str) and item.strip()):
                yield path + (key,), item
            yield from walk(item, path + (key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk(item, path + (index,))


def reference_table(messages):
    owners = {}
    refs = {}
    for message in messages:
        if message["role"] == "assistant":
            for call in message.get("tool_calls") or []:
                owners[call["id"]] = call["function"]["name"]
        elif message["role"] == "tool":
            call_id = message.get("tool_call_id")
            if call_id in owners:
                for path, value in walk(decoded(message["content"])):
                    ref = Reference(call_id, path, value)
                    if ref not in refs.values():
                        refs[f"R{len(refs) + 1}"] = ref
    return refs


def augment_tools(tools, refs):
    """Keep all original literal choices and add reference-object alternatives."""
    tools = deepcopy(tools)
    for tool in tools:
        params = tool["function"]["parameters"]
        for key, spec in params.get("properties", {}).items():
            target_type = TYPES.get(spec.get("type"))
            if not IDENTIFIER.search(key) or target_type is None:
                continue
            valid = [name for name, ref in refs.items() if type(ref.value) is target_type]
            if valid:
                params["properties"][key] = {"anyOf": [spec, {
                    "type": "object",
                    "properties": {"observed_ref": {"type": "string", "enum": valid}},
                    "required": ["observed_ref"],
                    "additionalProperties": False,
                }]}
    return tools


def resolve_calls(calls, original_tools, refs):
    """Resolve pointers on eligible fields, without changing literal call choices."""
    schemas = {t["function"]["name"]: t["function"]["parameters"] for t in original_tools}
    output = deepcopy(calls)
    for call in output:
        function = call["function"]
        fields = json.loads(function["arguments"])
        if not isinstance(fields, dict):
            raise ValueError("expected named arguments")
        properties = schemas[function["name"]].get("properties", {})
        for key, field in fields.items():
            if not isinstance(field, dict) or "observed_ref" not in field:
                continue
            spec = properties.get(key, {})
            target_type = TYPES.get(spec.get("type"))
            ref = refs.get(field["observed_ref"]) if isinstance(field["observed_ref"], str) else None
            if (field.keys() != {"observed_ref"} or not IDENTIFIER.search(key) or target_type is None
                    or ref is None or type(ref.value) is not target_type):
                raise ValueError("invalid observation reference")
            fields[key] = ref.value
        function["arguments"] = json.dumps(fields, ensure_ascii=False)
    return output
