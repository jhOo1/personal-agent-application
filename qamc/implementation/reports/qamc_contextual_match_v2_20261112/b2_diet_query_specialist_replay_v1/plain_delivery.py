"""Opt-in plain-text delivery at the raw Writer callback, before expression rendering."""
import json


def plain_text(raw):
    """Recover one unambiguous serialized text field without rewriting its contents."""
    if not isinstance(raw, str) or not raw.lstrip().startswith("{"):
        return raw
    try:
        fields = json.loads(raw, object_pairs_hook=list)
    except (ValueError, RecursionError):
        return raw
    if len(fields) != 1 or fields[0][0] != "final_text":
        return raw
    value = fields[0][1]
    return value if isinstance(value, str) and value.strip() else raw


def generate(task, sources, request, *, output_format):
    """The caller supplies the requested format. The default production route stays frozen."""
    from serve_correspondence import generate as dispatch

    def deliver(stage, wire):
        receipt = request(stage, wire)
        if stage == "Writer" and output_format == "plain_text" and receipt["status"] == "OK":
            return {**receipt, "answer": plain_text(receipt["answer"])}
        return receipt

    return dispatch(task, sources, deliver)
