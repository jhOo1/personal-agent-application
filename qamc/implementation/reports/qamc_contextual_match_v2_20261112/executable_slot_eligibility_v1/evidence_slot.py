"""Compile a single typed executable argument from explicit observed source bytes."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Pointer:
    source: str
    start: int
    end: int


def compile_argument(pointer, evidence, schema):
    """Return the literal bound value. Evidence must be fixed and available at runtime."""
    text = evidence[pointer.source]
    if (type(pointer.start) is not int or type(pointer.end) is not int
            or not 0 <= pointer.start < pointer.end <= len(text)):
        raise ValueError("invalid source slice")
    literal = text[pointer.start:pointer.end]
    kind = schema.get("type")
    if kind == "string" and literal.strip():
        value = literal
    elif kind == "integer" and re.fullmatch(r"-?(?:[1-9][0-9]*|0)", literal):
        adjacent = text[max(0, pointer.start - 1):pointer.start] + text[pointer.end:pointer.end + 1]
        if re.search(r"[0-9.+-]", adjacent):
            raise ValueError("integer must occupy an entire exact numeric token")
        value = int(literal)
    else:
        raise ValueError("argument has no supported literal decoding")
    if "enum" in schema and not any(type(value) is type(x) and value == x for x in schema["enum"]):
        raise ValueError("value is outside the schema enumeration")
    if kind == "integer" and not schema.get("minimum", value) <= value <= schema.get("maximum", value):
        raise ValueError("value is outside the schema range")
    return value
