"""Restrict the Expression channel to a closed set of presentation operations."""
import json

from qamc.common import parse_object


OPERATIONS = {
    "CONCISE": ("detail", "Keep the requested delivery complete while using concise, direct wording."),
    "DETAILED": ("detail", "Use enough explicit explanation to make the requested delivery clear."),
    "PLAIN_LANGUAGE": ("register", "Prefer plain language and explain necessary technical terms."),
    "TECHNICAL_LANGUAGE": ("register", "Use appropriate domain terminology without inventing details."),
    "PROFESSIONAL": ("tone", "Use a professional and respectful tone."),
    "WARM": ("tone", "Use a warm and respectful tone."),
    "DIRECT": ("tone", "Use a direct, neutral tone."),
    "BOLD_KEY_POINTS": ("emphasis", "Use bold emphasis on a few existing key points if the format allows."),
    "LIST_STRUCTURE": ("structure", "Use lists for existing parallel items if the requested format allows."),
    "HEADINGS": ("structure", "Use descriptive headings to organize existing parts if the format allows."),
    "FIRST_PERSON": ("voice", "Write the requested message from the sender's perspective without adding facts."),
}


def proposals(packet):
    expression = packet["uses"].get("expression", {})
    return [{"source_id": source["memory_id"], "text": source["text"],
             "proposed_expression": expression[source["memory_id"]]}
            for source in packet["history"] if source["memory_id"] in expression]


def restricted_ids(packet):
    uses = packet["uses"]
    content = set(uses.get("grounding", [])) | set(uses.get("influence", {}).get("positions", {}))
    return set(uses.get("expression", {})) - content


def decode(text, source_rows):
    originals = {row["source_id"]: row["text"] for row in source_rows}
    output = parse_object(text)
    if set(output) != {"operations"} or not isinstance(output["operations"], list):
        raise ValueError("Expected only the operation list")
    if len(output["operations"]) > len(OPERATIONS):
        raise ValueError("Too many operations")
    selections = {}
    for item in output["operations"]:
        if not isinstance(item, dict) or set(item) != {"source_id", "quote", "operation"}:
            raise ValueError("Unexpected operation contract")
        source, quote, op = (item[key] for key in ("source_id", "quote", "operation"))
        if (not all(isinstance(value, str) for value in (source, quote, op))
                or source not in originals or op not in OPERATIONS
                or not quote.strip() or len(quote) > 240 or quote not in originals[source]):
            raise ValueError("Operation lacks a bound source and an exact quote")
        selections.setdefault(OPERATIONS[op][0], set()).add(op)
    return [op for op, (kind, _) in OPERATIONS.items() if selections.get(kind) == {op}]


def writer_packet(packet, operations, hide_expression_evidence):
    removed = restricted_ids(packet) if hide_expression_evidence else set()
    return {**packet, "history": [source for source in packet["history"] if source["memory_id"] not in removed],
            "uses": {key: val for key, val in packet["uses"].items() if key != "expression"},
            "presentation": [OPERATIONS[op][1] for op in operations]}
