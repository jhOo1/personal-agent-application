"""Read the registered exposed RPEval business inputs and their frozen preparation hashes."""
import json
import re

import phase


def field(reader, name, indent, span):
    """Decode one named object or array without visiting adjacent judge/answer blocks."""
    padding = b" " * indent
    head = reader.match(b"^" + padding + json.dumps(name).encode() + br": (\{|\[)([}\]]?),?$", span)
    if not head:
        raise ValueError("Structured field unavailable: " + name)
    if head.group(2):
        return json.loads(head.group(1) + head.group(2))
    close = b"}" if head.group(1) == b"{" else b"]"
    tail = reader.match(b"^" + padding + b"(" + re.escape(close) + br"),?$", (head.end(), span[1]))
    if not tail:
        raise ValueError("Incomplete structured field: " + name)
    return json.loads(reader.data[head.start(1):tail.end(1)])


def read_inputs(pin):
    path = phase.PRIVATE / "INPUTS.json"
    if path.is_file():
        return json.loads(path.read_text())
    upper = json.loads((phase.PRIVATE / "UPPER.json").read_text())
    if upper["decision"] != "CONTINUE":
        raise ValueError("Initial opportunity check closed the study")
    phase.access("03_admitted_online_inputs", ["IPE-open RPEval task and ordered original sources",
        "preparation request hashes and prior packet presence", "native FULL input order and query only"], pin)
    phase.PREFIXES = tuple(dict.fromkeys((*phase.PREFIXES, "rpeval/pa_transfer_20261109/")))
    with phase.project(phase.WIDE) as wide, phase.project(phase.NATIVE) as native:
        roster = phase.metadata(wide, native)
        if phase.digest(roster) != upper["projection_digest"]:
            raise ValueError("Previously read membership changed")
        admitted = {u.encode() for u,c in roster.items() if c["open"]}
        cards = {}
        for raw, span in wide.entries(admitted):
            uid = raw.decode()
            c = {k: field(wide, k, 6, span) for k in ("task", "sources", "request_hashes")}
            if set(c["task"]) != {"query", "facts", "current_context"} or not c["sources"]:
                raise ValueError("Unexpected task contract")
            expected = ["M" + str(i) for i in range(roster[uid]["positions"])]
            if ([s["memory_id"] for s in c["sources"]] != expected
                    or any(set(s) != {"memory_id", "text"} for s in c["sources"])):
                raise ValueError("Original candidate identities changed")
            c["reuse_general"] = wide.scalar("reuse_general", 6, span)
            c["uid"] = uid
            cards[uid] = c
        for raw, span in native.entries(admitted):
            c = cards[raw.decode()]
            full = field(native, "FULL", 8, native.block("wires", 6, span))
            content = full["messages"][-1]["content"]
            personas, sep, remainder = content.partition("<Personas>\n")[2].partition("\n<Question>\n")
            query, end, _ = remainder.partition("\n<Intents>\n")
            if (not sep or not end or query != c["task"]["query"]
                    or json.loads(personas) != [s["text"] for s in c["sources"]]):
                raise ValueError("Native writer source order or task changed")
    phase.frozen(path, {"roster": roster, "cards": cards})
    return {"roster": roster, "cards": cards}
