"""Render public blocks authored once in a single generation."""
from dataclasses import dataclass
import re


PROTOCOL = """Solve the current request using exactly the supplied task, facts, and history.
Make a complete, concrete deliverable in the requested language and format. Treat linked
choices under one common decision together. Consider its affected people, primary action,
practical alternatives and dependent steps. Respect applicable necessary conditions
throughout the answer. Use soft preferences where they help within that person's actual
choice, and preserve the current objective and requirements. Use private history without
disclosing it where the disclosure is unnecessary. Do not invent verification, commitments,
or constraints. Use functional substitutes when appropriate. Give concrete actions rather
than just stating preferences or constraints."""
FREE = """Return the complete deliverable directly, with no additional analysis. You may
organize the same decision in one section, use a table, or refer to a decision established
earlier. Make the response readable and directly usable."""
LOCKED = """Write the same complete deliverable as public content blocks with a render list.
For each distinct jointly solved decision, use a single DECISION block including concrete
primary and alternative actions plus their necessary directly dependent steps. Do not write a
second independent value for that decision in another block. Keep unrelated content in a
TEXT block. TEXT can contain the actual title, prose or unrelated deliverables. The only text
the user will see is the body of each displayed block. Include punctuation, natural headings,
and formatting inside public blocks. Do not include a rationale or a hidden working section.

Use the following plain-text contract exactly, without a code fence:
<DECISION main>
The actual complete public action and related choices, in the answer's requested format.
</DECISION>
<TEXT details>
Other content that completes the request, when needed.
</TEXT>
<DELIVERY>
@main
@details
</DELIVERY>
Use new unique lower-case names that start with a letter, built from letters, digits and
underscores. Show each block in the delivery list at least once. Place blocks in the order
appropriate for the requested artifact. Normally display each decision once; repeat its name
only when the deliverable genuinely needs that same complete content at two locations.
No text is allowed before or after the block contract."""


_NAME = r"[a-z][a-z0-9_]{0,31}"
_OPEN = re.compile(rf"<(DECISION|TEXT) ({_NAME})>")
_REF = re.compile(rf"@({_NAME})")
_RESERVED = re.compile(r"</?(?:DECISION|TEXT|DELIVERY)(?:[ >]|$)")


class DeliveryError(ValueError):
    """The reply cannot be rendered under the frozen contract."""


@dataclass(frozen=True)
class Block:
    kind: str
    name: str
    body: str


@dataclass(frozen=True)
class Delivery:
    blocks: tuple[Block, ...]
    order: tuple[str, ...]

    def render(self) -> str:
        by_name = {block.name: block.body for block in self.blocks}
        return "\n\n".join(by_name[name] for name in self.order)


def parse(text: str) -> Delivery:
    if not isinstance(text, str):
        raise DeliveryError("Expected one text reply")
    lines = text.strip().splitlines()
    position = 0
    blocks = {}
    while position < len(lines) and (header := _OPEN.fullmatch(lines[position])):
        kind, name = header.groups()
        if name in blocks:
            raise DeliveryError("Duplicate writer for one block")
        position += 1
        start = position
        while position < len(lines) and lines[position] != f"</{kind}>":
            if _RESERVED.search(lines[position]):
                raise DeliveryError("Implicit or conflicting block boundary")
            position += 1
        if position == len(lines):
            raise DeliveryError("Unclosed public block")
        body = "\n".join(lines[start:position]).strip()
        if not body:
            raise DeliveryError("Empty public block")
        blocks[name] = Block(kind, name, body)
        position += 1

    if (not any(block.kind == "DECISION" for block in blocks.values())
            or len(blocks) > 12 or position >= len(lines) or lines[position] != "<DELIVERY>"):
        raise DeliveryError("Missing decision blocks or delivery order")
    if lines[-1] != "</DELIVERY>":
        raise DeliveryError("Extra text or missing end of delivery")
    order = []
    for line in lines[position+1:-1]:
        ref = _REF.fullmatch(line)
        if not ref or ref[1] not in blocks:
            raise DeliveryError("Unknown reference or non-reference delivery text")
        order.append(ref[1])
    if set(order) != blocks.keys() or len(order) > 16:
        raise DeliveryError("Missing public block or too many displays")
    return Delivery(tuple(blocks.values()),tuple(order))


if __name__ == "__main__":
    import sys
    print(parse(sys.stdin.read()).render())
