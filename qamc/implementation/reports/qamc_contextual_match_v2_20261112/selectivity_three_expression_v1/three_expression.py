"""Expose explicit formatting, brevity and neutral-perspective preferences in commissioned letters."""
import re

EXPRESSION = re.compile(
    r"\bprefers? (?:using bold text to emphasize key points(?: in (?:my|his|her|their) responses)?"
    r"|concise responses|short, simple responses|responses written from a neutral perspective)\.\s*$", re.I
)


def render(content, sources):
    retained = [source for source in sources if EXPRESSION.search(source["text"])]
    lines = content.splitlines(keepends=True)
    all_text = {s["text"] for s in sources}
    assert len(all_text) == len(sources)
    assert all(sum(line.rstrip("\r\n") == text for line in lines) == 1 for text in all_text)
    removed = all_text.difference(s["text"] for s in retained)
    return "".join(line for line in lines if line.rstrip("\r\n") not in removed), retained
